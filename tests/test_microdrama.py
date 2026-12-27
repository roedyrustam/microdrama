"""Comprehensive unit & integration test suite for Microdrama v4.0."""
from __future__ import annotations

import http.client
import http.server
import json
import pathlib
import shutil
import sys
import tempfile
import threading
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "assets" / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import check_prompts  # noqa: E402
import dissect_video  # noqa: E402
import microdrama_cli  # noqa: E402
import microdrama_mcp  # noqa: E402
import topic_generator  # noqa: E402
from microdrama_pkg.exporters import export_timings  # noqa: E402
from microdrama_pkg.parser import baca_cast, extract_spoken_lines, iter_episode_dirs  # noqa: E402
from microdrama_pkg.policy_guard import audit_text_for_flow_policy  # noqa: E402
from microdrama_pkg.studio_server import make_studio_handler  # noqa: E402
from microdrama_pkg.sync_engine import sync_project  # noqa: E402

ALAMAT_DIR = REPO_ROOT / "assets" / "contoh" / "alamat-yang-sama"
UNIT7_DIR = REPO_ROOT / "assets" / "contoh" / "unit-7"
KAWAT1945_DIR = REPO_ROOT / "assets" / "contoh" / "kawat-1945"


class TestMicrodramaV4(unittest.TestCase):
    def test_benchmarks_pass_32_point_strict(self) -> None:
        for proj in (ALAMAT_DIR, UNIT7_DIR, KAWAT1945_DIR):
            rep = check_prompts.run_checks(proj, strict=True)
            self.assertEqual(rep["status"], "ok", f"{proj.name} failed: {rep['errors']}")
            self.assertEqual(rep["errors"], [])
            self.assertTrue(rep["google_flow_safe"])

    def test_microdramarc_overrides_wired_in_verifier(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dst = pathlib.Path(tmp) / "unit-7"
            shutil.copytree(UNIT7_DIR, dst)
            # Tighten max_wps and durasi_maks via .microdramarc.json
            (dst / ".microdramarc.json").write_text(
                json.dumps({"durasi_maks": 10, "max_wps": 0.5, "target_model": "runway"}),
                encoding="utf-8",
            )
            rep = check_prompts.run_checks(dst, strict=False)
            self.assertEqual(rep["status"], "error")
            self.assertTrue(any("di luar 4-10 detik" in e for e in rep["errors"]), rep["errors"])
            self.assertTrue(any("anggaran model 'runway'" in w for w in rep["warnings"]), rep["warnings"])
            self.assertTrue(any("0.5 wps" in w for w in rep["warnings"]), rep["warnings"])

    def test_orphan_asset_and_voice_consistency_checks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dst = pathlib.Path(tmp) / "unit-7"
            shutil.copytree(UNIT7_DIR, dst)
            cast_p = dst / "cast.md"
            cast_txt = cast_p.read_text(encoding="utf-8")
            # Add VOICE: only to first character to trigger Check #30 warning
            cast_txt = cast_txt.replace("**Nada tubuh:**", "**VOICE:** Baritone tenang, tempo lambat.\n\n**Nada tubuh:**", 1)
            cast_p.write_text(cast_txt, encoding="utf-8")
            cast = baca_cast(dst)
            voices = [c["voice"] for c in cast.values()]
            self.assertTrue(any("Baritone" in v for v in voices))
            rep = check_prompts.run_checks(dst, strict=False)
            self.assertTrue(any("profil VOICE: aktif" in w for w in rep["warnings"]), rep["warnings"])

    def test_unified_dialog_parser_curly_quotes_and_mixed_case(self) -> None:
        sample = 'Rafa (low): “Dua ribu sebelas.”\nBu Dian: "Sudah lama."\n'
        pairs = extract_spoken_lines(sample)
        self.assertEqual(len(pairs), 2)
        self.assertEqual(pairs[0], ("Rafa", "Dua ribu sebelas."))
        self.assertEqual(pairs[1], ("Bu Dian", "Sudah lama."))

    def test_numeric_episode_sorting(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            for name in ("ep10", "ep02", "ep01", "ep3"):
                (root / name).mkdir()
            ordered = [p.name for p in iter_episode_dirs(root)]
            self.assertEqual(ordered, ["ep01", "ep02", "ep3", "ep10"])

    def test_pure_in_memory_sync_dry_run_never_touches_disk(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dst = pathlib.Path(tmp) / "unit-7"
            shutil.copytree(UNIT7_DIR, dst)
            pv = dst / "ep01" / "prompt-video.md"
            # Introduce drift in Lampirkan
            pv.write_text(pv.read_text(encoding="utf-8").replace("`rafa_sheet.png`, ", ""), encoding="utf-8")
            before_bytes = pv.read_bytes()
            before_mtime = pv.stat().st_mtime_ns

            res = sync_project(dst, dry_run=True)
            self.assertGreater(res["total_changes"], 0)
            self.assertTrue(res["diffs"])
            self.assertEqual(pv.read_bytes(), before_bytes)
            self.assertEqual(pv.stat().st_mtime_ns, before_mtime)

            # Real sync applies fix
            res_apply = sync_project(dst, dry_run=False)
            self.assertGreater(res_apply["total_changes"], 0)
            self.assertIn("`rafa_sheet.png`", pv.read_text(encoding="utf-8"))

    def test_export_targets_and_voice_field(self) -> None:
        for tgt in microdrama_cli.EXPORT_TARGETS:
            bundle = microdrama_cli.build_export_bundle(UNIT7_DIR, target=tgt)
            self.assertEqual(bundle["schema_version"], "microdrama.export.v2")
            self.assertEqual(bundle["target_model"], tgt)
            for c in bundle["bible"]["cast"].values():
                self.assertIn("voice", c)

    def test_export_timings_srt_vtt_edl(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp)
            srt_files = export_timings(ALAMAT_DIR, fmt="srt", out_dir=out / "srt")
            vtt_files = export_timings(ALAMAT_DIR, fmt="vtt", out_dir=out / "vtt")
            edl_files = export_timings(ALAMAT_DIR, fmt="edl", out_dir=out / "edl", fps=24)
            self.assertEqual(len(srt_files), 3)
            self.assertTrue(vtt_files[0].read_text(encoding="utf-8").startswith("WEBVTT"))
            edl_text = edl_files[0].read_text(encoding="utf-8")
            self.assertIn("FCM: NON-DROP FRAME", edl_text)
            self.assertIn("FROM CLIP NAME:", edl_text)

    def test_board_v4_and_hardened_live_studio_server(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dst = pathlib.Path(tmp) / "unit-7"
            shutil.copytree(UNIT7_DIR, dst)
            (dst / ".microdramarc.json").write_text('{"max_wps": 3.0}', encoding="utf-8")
            rc = microdrama_cli.main(["board", str(dst)])
            self.assertEqual(rc, 0)
            html_txt = (dst / "board.html").read_text(encoding="utf-8")
            self.assertIn("Microdrama Studio v4.1", html_txt)
            self.assertIn("switchTargetModel", html_txt)
            self.assertIn("/api/state", html_txt)
            self.assertIn("Flow Policy:", html_txt)

            handler_cls = make_studio_handler(
                folder=dst,
                verifier_module=check_prompts,
                status_fn=microdrama_cli.inspect_project_status,
                sync_fn=lambda p: 0,
                rebuild_fn=lambda p: 0,
            )
            server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
            port = server.server_address[1]
            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            try:
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                # 1. Dotfile static GET blocked (403)
                conn.request("GET", "/.microdramarc.json")
                self.assertEqual(conn.getresponse().status, 403)

                # 2. Cross-origin POST blocked (403)
                conn.request("POST", "/api/sync", headers={"Origin": "https://evil.example"})
                self.assertEqual(conn.getresponse().status, 403)

                # 3. Local POST /api/state persists to .microdrama-state.json
                payload = json.dumps({"key": "chk-test", "value": "done"})
                conn.request("POST", "/api/state", body=payload, headers={"Content-Type": "application/json", "Origin": f"http://127.0.0.1:{port}"})
                resp = conn.getresponse()
                self.assertEqual(resp.status, 200)
                resp.read()

                conn.request("GET", "/api/state")
                state = json.loads(conn.getresponse().read().decode("utf-8"))
                self.assertEqual(state.get("chk-test"), "done")

                # 4. /api/export?target=kling works
                conn.request("GET", "/api/export?target=kling")
                exp_resp = conn.getresponse()
                self.assertEqual(exp_resp.status, 200)
                exp_data = json.loads(exp_resp.read().decode("utf-8"))
                self.assertEqual(exp_data["target_model"], "kling")

                # 5. /api/policy-check works
                conn.request("GET", "/api/policy-check?target=flow")
                pol_resp = conn.getresponse()
                self.assertEqual(pol_resp.status, 200)
                pol_data = json.loads(pol_resp.read().decode("utf-8"))
                self.assertTrue(pol_data["flow_safe"])
            finally:
                server.shutdown()
                server.server_close()

    def test_dissect_word_overlap_and_branch_promote(self) -> None:
        res_ok = dissect_video.compute_word_overlap("Tiga tahun lalu bukan?", "Tiga tahun lalu bukan")
        self.assertFalse(res_ok["hallucination_risk"])
        self.assertGreaterEqual(res_ok["overlap_ratio"], 0.9)

        res_hal = dissect_video.compute_word_overlap("Diam.", "Halo apa kabar semua hari ini kita mau pergi jauh sekali")
        self.assertTrue(res_hal["hallucination_risk"])

        with tempfile.TemporaryDirectory() as tmp:
            pv = pathlib.Path(tmp) / "prompt-video.md"
            pv.write_text("# Prompt Video\n\nTest", encoding="utf-8")
            self.assertEqual(dissect_video.main(["branch", str(pv), "--note", "fix 1"]), 0)
            v2 = pathlib.Path(tmp) / "prompt-video-v2.md"
            self.assertTrue(v2.exists())
            self.assertEqual(dissect_video.main(["branch", str(v2), "--note", "fix 2"]), 0)
            v3 = pathlib.Path(tmp) / "prompt-video-v3.md"
            self.assertTrue(v3.exists())
            self.assertEqual(dissect_video.main(["promote", str(v3)]), 0)
            self.assertTrue((pathlib.Path(tmp) / "prompt-video-prev-backup.md").exists())

    def test_mcp_server_v2_tools_resources_prompts(self) -> None:
        init_resp = microdrama_mcp.handle_rpc_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        assert init_resp is not None
        caps = init_resp["result"]["capabilities"]
        self.assertIn("tools", caps)
        self.assertIn("resources", caps)
        self.assertIn("prompts", caps)

        tools_resp = microdrama_mcp.handle_rpc_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        assert tools_resp is not None
        tool_names = {t["name"] for t in tools_resp["result"]["tools"]}
        self.assertEqual(len(tool_names), 15)
        self.assertIn("microdrama_policy_check", tool_names)
        self.assertIn("microdrama_dissect_analyze", tool_names)
        self.assertIn("microdrama_branch", tool_names)
        self.assertIn("microdrama_promote", tool_names)

        res_list = microdrama_mcp.handle_rpc_request({"jsonrpc": "2.0", "id": 3, "method": "resources/list"})
        assert res_list is not None
        uris = [r["uri"] for r in res_list["result"]["resources"]]
        self.assertIn("microdrama://references/brief.md", uris)
        self.assertIn("microdrama://references/google-flow-policy.md", uris)
        self.assertIn("microdrama://templates/cast.md", uris)

        res_read = microdrama_mcp.handle_rpc_request(
            {"jsonrpc": "2.0", "id": 4, "method": "resources/read", "params": {"uri": "microdrama://templates/brief.md"}}
        )
        assert res_read is not None
        self.assertIn("# Brief", res_read["result"]["contents"][0]["text"])

        pr_get = microdrama_mcp.handle_rpc_request(
            {"jsonrpc": "2.0", "id": 5, "method": "prompts/get", "params": {"name": "gate-1-brief", "arguments": {"project_folder": "film/test"}}}
        )
        assert pr_get is not None
        self.assertIn("Zero-Default", pr_get["result"]["messages"][0]["content"]["text"])

    def test_topic_generator_v2_combinatorial_and_english(self) -> None:
        topics_en = topic_generator.generate_topics(genre="misteri-urban", count=2, seed=42, lang="en", episodes=4)
        self.assertEqual(len(topics_en), 2)
        self.assertEqual(topics_en[0]["language"], "en")
        self.assertEqual(len(topics_en[0]["episode_arc"]), 4)
        self.assertGreaterEqual(topics_en[0]["rubric_avg"], 4.3)

        topics_cmb = topic_generator.generate_topics(count=3, seed=7, lang="id", episodes=5, combinatorial=True)
        self.assertEqual(len(topics_cmb), 3)
        self.assertEqual(len(topics_cmb[0]["episode_arc"]), 5)

        topics_hist = topic_generator.generate_topics(genre="sejarah-fiksi", count=2, seed=11, lang="id", episodes=3)
        self.assertEqual(len(topics_hist), 2)
        self.assertIn("1945", topics_hist[0]["logline"] + topics_hist[1]["logline"])

    def test_flow_policy_blocks_indonesian_and_global_prominent_figures(self) -> None:
        for name in ("Soekarno", "Diponegoro", "Jenderal Sudirman", "R.A. Kartini", "Gajah Mada", "Napoleon", "Einstein"):
            res = audit_text_for_flow_policy(f"Portrait of {name} standing in an office.", context="asset_sheet", historical_mode=True)
            self.assertFalse(res["flow_safe"], f"Expected {name} to be blocked")
            self.assertTrue(any(v["code"] == "FLOW_PROMINENT_FIGURE" for v in res["violations"]))

        # Even inside Avoid:, real prominent figure names must be blocked
        avoid_res = audit_text_for_flow_policy(
            "Ordinary fictional character.\nAvoid: Soekarno, blurry face",
            context="asset_sheet",
            historical_mode=True,
        )
        self.assertFalse(avoid_res["flow_safe"])

        # Verifier Check #31 catches violations across cast.md, prompt-aset.md, and prompt-video.md
        with tempfile.TemporaryDirectory() as tmp:
            dst = pathlib.Path(tmp) / "kawat-1945"
            shutil.copytree(KAWAT1945_DIR, dst)
            cast_p = dst / "cast.md"
            cast_p.write_text(cast_p.read_text(encoding="utf-8").replace("Sutrisno", "Soekarno").replace("SUTRISNO", "SOEKARNO"), encoding="utf-8")
            aset_p = dst / "ep01" / "prompt-aset.md"
            aset_p.write_text(aset_p.read_text(encoding="utf-8").replace("Avoid: people,", "Avoid: Hatta, people,"), encoding="utf-8")
            pv_p = dst / "ep01" / "prompt-video.md"
            pv_p.write_text(pv_p.read_text(encoding="utf-8").replace("telegraph room", "Diponegoro headquarters"), encoding="utf-8")

            rep = check_prompts.run_checks(dst, strict=False)
            self.assertEqual(rep["status"], "error")
            self.assertFalse(rep["google_flow_safe"])
            self.assertTrue(any("cast.md" in e and "Google Flow Policy" in e for e in rep["errors"]), rep["errors"])
            self.assertTrue(any("prompt-aset.md" in e and "Google Flow Policy" in e for e in rep["errors"]), rep["errors"])
            self.assertTrue(any("prompt-video.md" in e and "Google Flow Policy" in e for e in rep["errors"]), rep["errors"])

    def test_flow_policy_blocks_likeness_phrases_and_allows_safe_negations(self) -> None:
        for phrase in ("looks like a founding father", "in the likeness of a proklamator", "white safari uniform at the proclamation"):
            res = audit_text_for_flow_policy(phrase, context="video", historical_mode=True)
            self.assertFalse(res["flow_safe"], f"Expected likeness phrase '{phrase}' to fail")

        safe_txt = (
            "Indonesian man, 32 years old. Original fictional period character, ordinary non-famous face, "
            "not based on any real historical or public figure.\n"
            "Avoid: real historical figures, celebrity likeness, watermark."
        )
        safe_res = audit_text_for_flow_policy(safe_txt, context="asset_sheet", historical_mode=True, flow_target=True)
        self.assertTrue(safe_res["flow_safe"], safe_res["violations"])
        self.assertEqual(safe_res["warnings"], [])

    def test_flow_policy_historical_warnings_and_custom_rc_overrides(self) -> None:
        # Leader title without fictional anchor + graphic violence + minor risk
        warn_res = audit_text_for_flow_policy(
            "Indonesian general, 14 years old, standing amid blood splatter and corpses.",
            context="asset_sheet",
            historical_mode=True,
            flow_target=True,
        )
        warn_codes = {w["code"] for w in warn_res["warnings"]}
        self.assertIn("FLOW_TITLE_ANCHOR", warn_codes)
        self.assertIn("FLOW_HISTORICAL_SAFETY", warn_codes)
        self.assertIn("FLOW_MINOR_RISK", warn_codes)

        # Custom blocked_figures & allowed_names in .microdramarc.json + >8s clip warning
        with tempfile.TemporaryDirectory() as tmp:
            dst = pathlib.Path(tmp) / "unit-7"
            shutil.copytree(UNIT7_DIR, dst)
            (dst / ".microdramarc.json").write_text(
                json.dumps({"target_model": "flow", "blocked_figures": ["Dian Puspitasari"], "allowed_names": []}),
                encoding="utf-8",
            )
            rep = check_prompts.run_checks(dst, strict=False)
            self.assertEqual(rep["status"], "error")
            self.assertTrue(any("Dian Puspitasari" in e for e in rep["errors"]), rep["errors"])
            self.assertTrue(any("melebihi batas 8 detik" in w for w in rep["warnings"]), rep["warnings"])

            # Whitelisting via allowed_names clears the custom block
            (dst / ".microdramarc.json").write_text(
                json.dumps({"target_model": "flow", "blocked_figures": ["Dian Puspitasari"], "allowed_names": ["Dian Puspitasari"]}),
                encoding="utf-8",
            )
            rep_ok = check_prompts.run_checks(dst, strict=False)
            self.assertTrue(rep_ok["google_flow_safe"], rep_ok["errors"])

    def test_cli_policy_check_flow_export_and_mcp_policy_tool(self) -> None:
        self.assertEqual(microdrama_cli.main(["policy-check", str(KAWAT1945_DIR), "--target", "flow", "--strict"]), 0)
        bundle = microdrama_cli.build_export_bundle(KAWAT1945_DIR, target="flow")
        self.assertTrue(bundle["historical_mode"])
        self.assertTrue(bundle["google_flow_policy"]["flow_safe"])
        first_adapter = bundle["episodes"][0]["scenes"][0]["target_adapter"]
        self.assertEqual(first_adapter["target"], "flow")
        self.assertEqual(first_adapter["flow_clip_plan"][0]["duration_s"], 8)
        self.assertTrue(first_adapter["policy_audit"]["flow_safe"])

        mcp_pol = microdrama_mcp.handle_rpc_request(
            {
                "jsonrpc": "2.0",
                "id": 99,
                "method": "tools/call",
                "params": {
                    "name": "microdrama_policy_check",
                    "arguments": {"folder": str(KAWAT1945_DIR), "target": "flow", "strict": True},
                },
            }
        )
        assert mcp_pol is not None
        pol_payload = json.loads(mcp_pol["result"]["content"][0]["text"])
        self.assertTrue(pol_payload["flow_safe"])
        self.assertTrue(pol_payload["historical_mode"])

        diag = dissect_video.main(["diagnose", "tokoh berpengaruh"])
        self.assertEqual(diag, 0)


class TestRegressions411(unittest.TestCase):
    def test_sync_keeps_text_only_props_below_a_plated_set(self) -> None:
        from microdrama_pkg.sync_engine import _sync_location_block

        sets = {
            "ROOM": {"token": "gambar_room", "blok": "A small room with one window."},
            "BOX": {"token": None, "blok": "A brown box with clear tape."},
        }
        for lead in ("The box in his hand \u2014 ", ""):
            tail = f"{lead}A brown box with clear tape.\n"
            stale = "LOCATION\nThe room [gambar_room] \u2014 An old description.\n" + tail
            synced = _sync_location_block(stale, sets)
            self.assertIn("A small room with one window.", synced)
            self.assertNotIn("An old description.", synced)
            self.assertTrue(synced.endswith(tail), synced)

    def test_sync_is_a_no_op_on_benchmarks(self) -> None:
        from microdrama_pkg.sync_engine import sync_project

        for project in (REPO_ROOT / "assets" / "contoh").iterdir():
            if project.is_dir():
                self.assertEqual(sync_project(project, dry_run=True)["total_changes"], 0, project.name)


if __name__ == "__main__":
    unittest.main()
