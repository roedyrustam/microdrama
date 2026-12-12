#!/usr/bin/env python3
"""Automated Microdrama Topic & Concept Premise Generator v4.0 (Python 3.10+ stdlib only).

Generates high-retention vertical microdrama topics, hooks, multi-episode arc outlines,
and 7-gate compliant concept packages (curated catalog + combinatorial engine, ID & EN).
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from typing import Any

GENRE_CATALOG: dict[str, list[dict[str, Any]]] = {
    "balas-dendam": [
        {
            "id": "bd-01",
            "title": "Baju Kotor Pewaris Tunggal",
            "logline": "Seorang teknisi AC pabrik diremehkan oleh direktur baru di depan ratusan karyawan, sebelum nomor seri pada cincin peraknya membuka dokumen kepemilikan saham mutlak.",
            "hook_audio": "Bising denting baki besi terlempar ke lantai ubin marmer, disusul keheningan mendadak.",
            "hook_visual": "Sepatu pantofel menginjak surat wasiat yang basah kuyup di bawah tangga pabrik.",
            "premise_lines": [
                "Premis: Rama (30) bekerja sebagai teknisi pendingin ruangan di pabrik tekstil yang sebenarnya didirikan kakeknya.",
                "Pemicu: Direktur baru memotong gaji harian buruh dan menumpahkan kopi panas ke sepatu Rama saat inspeksi.",
                "Krisis: Rama memiliki 15 detik sebelum gerbang utama disegel untuk membuktikan identitas aslinya lewat stempel cap darah kakeknya.",
            ],
            "char_protagonist": "Rama, 30 tahun, kemeja drill kelabu berdebu arang, tatapan dingin tak berkedip, jam tangan kulit retak-retak.",
            "char_antagonist": "Kevin, 34 tahun, jas pinstripe tanpa dasi, cincin giok imitasi di jempol, sering menepuk bahu orang dengan nada merendahkan.",
            "sets": ["Ruang kompresor bawah tanah pabrik yang bising uap", "Lobi marmer mengkilap dengan lampu kristal redup"],
            "rubric": {"hook": 5, "spesifik": 5, "detail_meleset": 5, "dialog": 4, "diam": 5, "tanam_bayar": 5, "akhir": 4},
        },
        {
            "id": "bd-02",
            "title": "Gadai Terakhir Sang Juara",
            "logline": "Mantan atlet tembak presisi yang kini menjadi kurir paket mengantarkan kiriman ke vila terpencil, hanya untuk mendapati paket itu berisi lencana kejuaraannya yang dicuri lima tahun lalu.",
            "hook_audio": "Ketukan tiga kali di pintu kayu tebal, disusul suara kokangan pistol angin dari balik kisi jendela.",
            "hook_visual": "Tetesan air hujan dari ujung helm ojek mengenai amplop cokelat berstempel lilin merah.",
            "premise_lines": [
                "Premis: Dani (32) mengubur masa lalunya sebagai penembak jitu nasional demi merawat adiknya yang sakit.",
                "Pemicu: Paket COD tanpa nama penerima membimbingnya ke ruang bawah tanah rumah ketua komite yang memfitnahnya.",
                "Krisis: Ia dipaksa memilih menembak target siluet dalam 5 detik atau dokumen bukti fitnah dibakar di perapian.",
            ],
            "char_protagonist": "Dani, 32 tahun, jaket parasut hijau pudar berkerah tinggi, bekas kapalan tebal di jari telunjuk kanan, ransel kurir hitam kusam.",
            "char_antagonist": "Handoko, 52 tahun, kemeja batik sutra lengan panjang digulung rapi, kacamata bingkai emas, jemari selalu mengetuk meja.",
            "sets": ["Gang sempit pemukiman padat di tengah hujan deras", "Ruang kerja kayu jati dengan brankas besi terbuka"],
            "rubric": {"hook": 5, "spesifik": 5, "detail_meleset": 5, "dialog": 5, "diam": 4, "tanam_bayar": 5, "akhir": 4},
        },
    ],
    "misteri-urban": [
        {
            "id": "mu-01",
            "title": "Lantai 13 B yang Hilang",
            "logline": "Seorang staf kebersihan apartemen tua menemukan tombol lift bertuliskan 13B yang hanya muncul saat jarum jam menyentuh pukul 03.14 dini hari.",
            "hook_audio": "Denting bel lift bersuara ganda, disusul suara gesekan logam kabel seling di lorong gelap.",
            "hook_visual": "Cermin lift memperlihatkan pantulan koridor kosong, namun sensor pintu menolak menutup seolah terhalang sesuatu.",
            "premise_lines": [
                "Premis: Sarah (26) adalah petugas shift malam di apartemen tua berlantai 20 yang sedang sengketa.",
                "Pemicu: Saat membersihkan tombol lantai, ia melihat sidik jari basah di sela dinding partisi tombol 13 dan 14.",
                "Krisis: Pintu lift terbuka di lantai tanpa ventilasi dan ponselnya menerima pesan dari nomor unit yang sudah runtuh.",
            ],
            "char_protagonist": "Sarah, 26 tahun, rompi keselamatan jingga bergaris reflektif perak, rambut diikat cepol ketat, membawa walkie-talkie berlampu LED merah.",
            "char_antagonist": "Satpam Tua Marno, 58 tahun, seragam safari cokelat dengan badge pudar, selalu memutar tasbih hitam di saku kiri.",
            "sets": ["Kabin lift apartemen tua berdinding stainless kusam", "Koridor semen telanjang dengan pipa gantung meneteskan air"],
            "rubric": {"hook": 5, "spesifik": 5, "detail_meleset": 5, "dialog": 4, "diam": 5, "tanam_bayar": 5, "akhir": 5},
        },
        {
            "id": "mu-02",
            "title": "Paket Salah Alamat",
            "logline": "Seorang fotografer jalanan menerima kardus misterius tanpa nama pengirim yang berisi 36 lembar foto polaroid rumahnya sendiri yang diambil dari dalam lemarinya.",
            "hook_audio": "Suara disobeknya selotip cokelat tebal dengan derak lambat dan renyah di kamar tidur sepi.",
            "hook_visual": "Tangan gemetar menjatuhkan foto polaroid ke lantai parket, tampak punggung orang yang sedang memegang foto tersebut.",
            "premise_lines": [
                "Premis: Bima (28) tinggal sendirian di paviliun sewa gang sempit Menteng.",
                "Pemicu: Kardus bekas rokok ditaruh di depan pintunya saat ia baru saja pulang mengunci pintu dari dalam.",
                "Krisis: Foto polaroid terakhir bertuliskan tanggal hari ini dengan sudut pandang dari kisi ventilasi tepat di atas kepalanya.",
            ],
            "char_protagonist": "Bima, 28 tahun, kaos oblong hitam polos, celana kargo pudar berlutut robek halus, kamera saku analog menggantung di leher.",
            "char_antagonist": "Bayangan di balik tirai kaca buram, bertubuh jangkung mengenakan jas hujan plastik bening.",
            "sets": ["Kamar sewa sempit dengan jendela nako berdebu", "Lorong gang sempit berpagar seng berkarat"],
            "rubric": {"hook": 5, "spesifik": 5, "detail_meleset": 5, "dialog": 4, "diam": 5, "tanam_bayar": 5, "akhir": 4},
        },
    ],
    "identitas-rahasia": [
        {
            "id": "ir-01",
            "title": "Marmut di Meja Bundar",
            "logline": "Seorang akuntan magang pemalu menyelundupkan flashdisk rekaman transaksi fiktif di dalam sol sepatunya saat menghadiri jamuan makan malam direksi.",
            "hook_audio": "Berdentingnya sendok perak yang sengaja dijatuhkan ke gelas kristal, menghentikan tawa para eksekutif.",
            "hook_visual": "Tangan di bawah taplak meja putih sedang mencongkel tumit sepatu pantofel dengan jepit kertas logam.",
            "premise_lines": [
                "Premis: Aris (24) berpura-pura gugup dan ceroboh di hadapan dewan komisaris konglomerasi tambang.",
                "Pemicu: Audit eksternal tiba-tiba dimajukan malam ini dan pintu ruang perjamuan dikunci dari luar oleh satpam.",
                "Krisis: Pemeriksaan barang bawaan dimulai dari kursinya; flashdisk harus dipindahkan ke saku jas komisaris utama tanpa ketahuan.",
            ],
            "char_protagonist": "Aris, 24 tahun, kemeja putih lengan panjang agak kebesaran, kacamata minus tebal bertangkai hitam, map cokelat diapit di ketiak.",
            "char_antagonist": "Baskoro, 60 tahun, setelan jas wol abu-abu arang, arloji saku berantai emas, cerutu menyala di asbak marmer.",
            "sets": ["Ruang privat restoran lantai 42 berdinding kaca malam hari", "Dapur basah restoran dengan asap penggorengan tebal"],
            "rubric": {"hook": 5, "spesifik": 5, "detail_meleset": 5, "dialog": 5, "diam": 5, "tanam_bayar": 5, "akhir": 4},
        },
    ],
    "thriller-survival": [
        {
            "id": "ts-01",
            "title": "Sinyal Nol Menit",
            "logline": "Dua insinyur terperangkap di dalam kontainer pendingin dermaga yang sedang diangkat derek ke atas kapal kargo menuju laut lepas.",
            "hook_audio": "Derit kencang rantai derek baja yang mengencang mendadak, mengguncang dinding logam dengan bunyi menggelegar.",
            "hook_visual": "Uap napas putih pekat mengepul di kegelapan saat lampu darurat merah berkedip satu kali lalu mati.",
            "premise_lines": [
                "Premis: Rio dan Tania terkunci di kontainer muatan daging beku saat memeriksa kebocoran freon.",
                "Pemicu: Crane pelabuhan mengangkat kontainer dan menumpuknya di barisan ketiga dek kapal kargo.",
                "Krisis: Suhu turun ke minus 18 derajat dan baterai walkie-talkie hanya tersisa untuk satu panggilan transmisi.",
            ],
            "char_protagonist": "Rio, 29 tahun, parka tebal bernoda oli mesin, helm proyek kuning bergores dalam, senter kepala LED berkedip lemah.",
            "char_antagonist": "Tania, 31 tahun, coverall merah berlogo pelabuhan, sarung tangan termal tebal, tatapan waspada mencurigai Rio.",
            "sets": ["Bagian dalam kontainer berinsulasi es tebal", "Dek kapal kargo basah air asin di tengah badai"],
            "rubric": {"hook": 5, "spesifik": 5, "detail_meleset": 5, "dialog": 4, "diam": 5, "tanam_bayar": 5, "akhir": 5},
        },
    ],
    "romansa-konflik": [
        {
            "id": "rk-01",
            "title": "Tiga Belas Menit Sebelum Sah",
            "logline": "Mempelai wanita mengenali cincin kawin di jari calon suaminya sebagai cincin milik tunangannya yang hilang di laut lima tahun lalu.",
            "hook_audio": "Petikan senar biola yang putus berdering di tengah lagu pengiring masuk pengantin, memicu bisik-bisik tamu.",
            "hook_visual": "Buket bunga mawar putih jatuh ke karpet merah, menyingkap ukiran nama tergores di sisi dalam cincin emas pengantin pria.",
            "premise_lines": [
                "Premis: Clara (27) hendak mengucapkan janji nikah dengan pengusaha properti muda rekan ayahnya.",
                "Pemicu: Saat bertukar cincin, ukiran inisial tersembunyi di balik mata berlian terbaca jelas olehnya.",
                "Krisis: Ia punya 13 menit sebelum akta ditandatangani untuk membongkar siapa pria di hadapannya tanpa membuat ayahnya serangan jantung.",
            ],
            "char_protagonist": "Clara, 27 tahun, gaun pengantin satin sederhana tanpa renda berlebih, tudung transparan tipis, genggaman tangan dingin kaku.",
            "char_antagonist": "Julian, 30 tahun, tuksedo hitam pekat berkerah satin mengkilap, senyum ramah tenang yang tidak pernah sampai ke matanya.",
            "sets": ["Kamar rias pengantin berlampu hangat dengan cermin antik berkaki tiga", "Altar gereja tua bertabur kelopak bunga melati"],
            "rubric": {"hook": 5, "spesifik": 5, "detail_meleset": 5, "dialog": 5, "diam": 5, "tanam_bayar": 5, "akhir": 4},
        },
    ],
    "sejarah-fiksi": [
        {
            "id": "sj-01",
            "title": "Kawat Terakhir dari Jalan Pegangsaan",
            "logline": "Di ruang telegraf Jakarta tahun 1945, seorang operator muda fiktif menemukan pesan sandi yang sengaja ditahan atasannya sebelum siaran pagi mengudara.",
            "hook_audio": "Ketukan cepat kunci Morse kuningan berhenti mendadak, disusul suara stempel lilin ditekan ke amplop.",
            "hook_visual": "Pita kertas telegraf tergulung jatuh ke lantai papan jati, berhenti tepat di depan sepatu bot kulit usang.",
            "premise_lines": [
                "Premis: Sutrisno (24) adalah operator telegraf malam fiktif di kantor pos tua era 1945 (tokoh saksi sejarah biasa, tanpa tokoh nyata).",
                "Pemicu: Kepala pos senior menyegel salinan kawat terakhir dengan lilin merah dan melarang pengiriman hingga jam pergantian jaga.",
                "Krisis: Sutrisno hanya punya waktu sebelum lonceng pukul enam untuk meneruskan kawat lewat saluran cadangan tanpa meninggalkan sidik lilin.",
            ],
            "char_protagonist": "Sutrisno, 24 tahun, tokoh fiktif biasa era 1945, kemeja katun krem berlengan digulung, celana bahan abu tua, wajah tenang tidak mencolok.",
            "char_antagonist": "Marwoto, 51 tahun, tokoh fiktif biasa, jas tutup katun cokelat tua berkancing tulang, kacamata baca bulat tipis, selalu memegang stempel kuningan.",
            "sets": ["Ruang telegraf kayu jati era 1945 dengan jendela kisi berdebu dan lampu meja kuningan"],
            "rubric": {"hook": 5, "spesifik": 5, "detail_meleset": 5, "dialog": 4, "diam": 5, "tanam_bayar": 5, "akhir": 5},
        },
        {
            "id": "sj-02",
            "title": "Lentera di Dermaga Sunda Kelapa",
            "logline": "Seorang juru catat gudang rempah abad ke-19 menyadari daftar muatan kapal malam berbeda satu peti bersegel besi dari manifes resmi pelabuhan.",
            "hook_audio": "Derit tali rami kapal layar beradu dengan kayu dermaga, disusul bunyi gembok kuningan jatuh ke air.",
            "hook_visual": "Cahaya lentera minyak menyorot cap kayu yang sengaja dikikis dari sisi peti rempah di gudang batu.",
            "premise_lines": [
                "Premis: Darmo (29) bekerja sebagai juru tulis fiktif di gudang pelabuhan abad ke-19 (sudut pandang rakyat biasa, bebas figur berpengaruh nyata).",
                "Pemicu: Satu peti kayu tanpa ukiran pelabuhan diturunkan terakhir saat kabut laut menutup pandangan penjaga gerbang.",
                "Krisis: Ia harus menukar segel manifes sebelum kapal layar mengangkat jangkar bersama pasang subuh.",
            ],
            "char_protagonist": "Darmo, 29 tahun, tokoh fiktif biasa era kolonial, baju lurik katun pudar, celana komprang hitam, buku catatan kulit berdebu.",
            "char_antagonist": "Hendrik, 44 tahun, tokoh fiktif biasa, mantel linen putih berkerah tinggi lusuh, topi pet kain tua, membawa lentera badai tembaga.",
            "sets": ["Gudang batu pelabuhan tua dengan pintu kayu besar dan tumpukan karung goni"],
            "rubric": {"hook": 5, "spesifik": 5, "detail_meleset": 5, "dialog": 4, "diam": 5, "tanam_bayar": 5, "akhir": 4},
        },
    ],
}

_COMBO_POOLS: dict[str, dict[str, list[str]]] = {
    "id": {
        "archetypes": [
            "penjaga parkir basement rumah sakit",
            "kurir apotek shift tengah malam",
            "penjahit jas langganan pejabat",
            "teknisi CCTV gedung perkantoran",
            "resepsionis hotel tua pinggir kota",
        ],
        "anomalies": [
            "kunci cadangan dengan ukiran nomor kamar yang sudah dibongkar sepuluh tahun lalu",
            "kuitansi laundry atas nama orang yang baru saja dinyatakan hilang pagi ini",
            "rekaman suara berdurasi tujuh detik yang menyebut nama panggilan masa kecilnya",
            "arloji rusak yang jarumnya berhenti tepat pada menit pintu ruang arsip terbuka",
            "amplop tanpa perangko berisi foto pintu belakang rumahnya yang baru dicat",
        ],
        "settings": [
            "koridor basement berubin basah dengan lampu neon berkedip",
            "ruang arsip sempit berdebu dengan satu jendela kaca buram",
            "teras rumah tua berpintu kayu jati dan pagar besi berkarat",
            "dapur restoran kosong menjelang subuh",
        ],
        "clocks": [
            "pintu gerbang otomatis mengunci permanen dalam dua menit",
            "pergantian shift satpam tiba dalam sembilan puluh detik",
            "kereta terakhir melintas sebelum rekaman server terhapus otomatis",
            "tanda tangan akta waris disahkan sebelum lonceng pukul sembilan",
        ],
        "twists": [
            "benda bukti itu memiliki nomor seri yang cocok dengan kuitansi di saku tokoh utama sendiri",
            "rekaman CCTV di ruangan itu ternyata telah di-loop sejak sepuluh menit sebelum kejadian",
            "lawan bicaranya tahu nama panggilan masa kecil yang tidak pernah tertulis di dokumen resmi",
            "pintu darurat yang seharusnya terkunci dari dalam justru hangat seperti baru saja dipegang",
        ],
    },
    "en": {
        "archetypes": [
            "a night-shift hospital parking attendant",
            "a late-night pharmacy courier",
            "a quiet tailor for city council members",
            "an office building CCTV technician",
            "a front-desk clerk at a decaying highway hotel",
        ],
        "anomalies": [
            "a brass spare key stamped with a room number demolished ten years ago",
            "a dry-cleaning receipt bearing the name of a witness who vanished this morning",
            "a seven-second voice memo repeating a childhood nickname nobody alive knows",
            "a cracked wristwatch stopped at the exact minute the archive door unlocked",
            "an unstamped envelope holding a fresh photo of their own kitchen latch",
        ],
        "settings": [
            "a damp concrete basement corridor lit by a flickering fluorescent tube",
            "a narrow dusty archive room with a single frosted-glass door",
            "a quiet front porch with a weathered teak door and rusted iron gate",
            "an empty restaurant service kitchen just before dawn",
        ],
        "clocks": [
            "the automated steel gate seals shut in ninety seconds",
            "the guard shift rotation reaches the hallway in two minutes",
            "the server auto-purges the raw security feed at midnight",
            "the estate transfer is notarized before the nine o'clock chime",
        ],
        "twists": [
            "the serial number on the evidence matches a torn receipt inside the protagonist's own pocket",
            "the corridor security feed has been looped since ten minutes before they arrived",
            "the stranger across the table uses a private nickname never written on any record",
            "the emergency latch supposed to be bolted from inside is still warm to the touch",
        ],
    },
}

_REMIX_TWISTS = _COMBO_POOLS["id"]["twists"]


def list_genres() -> list[str]:
    """Return list of available genre keys."""
    return sorted(GENRE_CATALOG.keys())


def compute_rubric_average(rubric: dict[str, int]) -> float:
    """Compute rounded 2-decimal mean of numeric rubric entries."""
    vals = [int(v) for v in rubric.values()]
    return round(sum(vals) / len(vals), 2) if vals else 0.0


def _build_episode_arc(episodes: int, lang: str, anomaly: str, twist: str) -> list[dict[str, Any]]:
    arc: list[dict[str, Any]] = []
    for ep in range(1, max(1, episodes) + 1):
        if lang == "en":
            if ep == 1:
                beat = f"Discovery of {anomaly} breaks the ordinary routine."
                cliff = "A silent detail proves someone inside the room already knows."
            elif ep == episodes:
                beat = f"Confrontation under time pressure triggers the reversal: {twist}."
                cliff = "Final silence leaves the power balance permanently inverted."
            else:
                beat = f"Episode {ep} escalates the trap as the protagonist tests who is lying."
                cliff = "The safe exit turns out to be watched from the other side."
        else:
            if ep == 1:
                beat = f"Penemuan {anomaly} memecah rutinitas tenang tokoh utama."
                cliff = "Satu detail sunyi membuktikan ada orang di ruangan itu yang sudah tahu."
            elif ep == episodes:
                beat = f"Konfrontasi di bawah tekanan waktu membuka pembalik: {twist}."
                cliff = "Keheningan penutup membalik posisi kuasa secara permanen."
            else:
                beat = f"Episode {ep} mempersempit ruang gerak saat tokoh utama menguji siapa yang berbohong."
                cliff = "Jalan keluar yang dianggap aman ternyata diawasi dari sisi lain pintu."
        arc.append({"episode": ep, "beat": beat, "cliffhanger": cliff})
    return arc


def _synthesize_combinatorial_topic(
    genre: str,
    idx: int,
    rng: random.Random,
    lang: str,
    episodes: int,
) -> dict[str, Any]:
    if genre == "sejarah-fiksi":
        hist_pools = {
            "id": {
                "archetypes": [
                    "operator telegraf kantor pos tua tahun 1945 (tokoh fiktif biasa)",
                    "juru cetak surat kabar bawah tanah era 1940-an (tokoh fiktif biasa)",
                    "penjaga arsip stasiun kereta api era kolonial (tokoh fiktif biasa)",
                ],
                "anomalies": [
                    "gulungan pita sandi bertanggal esok hari yang sudah dicap lilin merah",
                    "klise foto kaca tua tanpa wajah yang sengaja diretakkan di pojok laci",
                    "kunci kuningan ruang arsip dengan label kertas polos tanpa tulisan",
                ],
                "settings": [
                    "ruang telegraf kayu jati era 1945 dengan lampu meja kap hijau redup",
                    "ruang cetak huruf timah sempit dengan jendela kisi berdebu",
                    "ruang arsip stasiun tua berubin terakota dan lemari besi berkarat",
                ],
                "clocks": [
                    "kereta pos malam berangkat dalam dua menit",
                    "pergantian jaga gerbang tiba sebelum pukul enam pagi",
                    "mesin cetak harus dibongkar sebelum inspeksi fajar",
                ],
                "twists": [
                    "cap lilin pada dokumen rahasia itu ternyata berasal dari cincin milik pengawasnya sendiri",
                    "salinan kawat yang dianggap hilang justru terselip di balik papan pengumuman kosong",
                    "suara langkah di luar jendela membuktikan saksi lain sudah menunggu sejak awal shift",
                ],
            },
            "en": {
                "archetypes": [
                    "a fictional 1945 telegraph operator (ordinary non-famous witness)",
                    "a fictional 19th-century harbour manifest clerk (ordinary non-famous witness)",
                    "a fictional wartime railway archive keeper (ordinary non-famous witness)",
                ],
                "anomalies": [
                    "an unmailed wax-sealed dispatch stamped one day ahead",
                    "a cracked glass negative showing only an empty wooden podium and floor shadow",
                    "a brass archive key wrapped in blank cotton twine",
                ],
                "settings": [
                    "a teakwood 1945 telegraph room lit by a single brass desk lamp",
                    "a stone harbour warehouse with heavy timber doors and dusty shutters",
                    "a narrow colonial railway archive with terracotta tiles and iron cabinets",
                ],
                "clocks": [
                    "the night dispatch train departs in ninety seconds",
                    "the dawn guard shift reaches the corridor before six",
                    "the harbour tide turns before the manifest ledger is locked",
                ],
                "twists": [
                    "the wax seal impression matches the brass signet inside the senior clerk's own pocket",
                    "the missing telegraph tape is hidden inside the clock pendulum case",
                    "the footsteps beyond the frosted glass belong to the courier sent hours earlier",
                ],
            },
        }
        pool = hist_pools["en" if lang == "en" else "id"]
    else:
        pool = _COMBO_POOLS["en" if lang == "en" else "id"]
    arch = rng.choice(pool["archetypes"])
    anom = rng.choice(pool["anomalies"])
    setting = rng.choice(pool["settings"])
    clock = rng.choice(pool["clocks"])
    twist = rng.choice(pool["twists"])
    rubric = {"hook": 5, "spesifik": 5, "detail_meleset": 5, "dialog": 4, "diam": 5, "tanam_bayar": 5, "akhir": 4}

    if lang == "en":
        title = f"Signal Behind Door {10 + idx}"
        logline = f"While working in {setting}, {arch} uncovers {anom}, realizing before {clock} that {twist}."
        hook_audio = "Sharp metallic click of a deadbolt turning from the wrong side of the door, followed by dead silence."
        hook_visual = f"Close-up of {anom} resting flat on the floor as footsteps pause just outside the frame."
        premise = [
            f"Story: {arch.capitalize()} keeps a strict daily routine inside {setting}.",
            f"Anomaly: {anom.capitalize()} appears where nothing should be.",
            f"Rule & Stakes: Before {clock}, they must prove the truth without alerting the person watching.",
        ]
        protag = f"Lead (30), {arch}, weathered work jacket, calm eyes, never leaves a door unlatched."
        antag = "Supervisor (48), crisp dark blazer, silver watch, speaks softly while blocking the doorway."
    else:
        title = f"Saksi di Balik Pintu {10 + idx}"
        logline = f"Di tengah rutinitasnya di {setting}, seorang {arch} menemukan {anom}, sebelum menyadari bahwa {twist}."
        hook_audio = "Bunyi klik kunci besi diputar pelan dari sisi yang seharusnya kosong, disusul hening total."
        hook_visual = f"Close-up {anom} tergeletak di lantai saat bayangan langkah kaki berhenti tepat di luar bingkai."
        premise = [
            f"Premis: Tokoh utama bekerja sebagai {arch} dengan rutinitas kaku di {setting}.",
            f"Pemicu: Ia menemukan {anom} tepat di tempat yang tidak mungkin disentuh orang luar.",
            f"Krisis: Sebelum {clock}, ia harus membongkar fakta bahwa {twist}.",
        ]
        protag = f"Tokoh Utama (30), {arch}, jaket kerja katun pudar, tatapan tenang, selalu mengunci pintu dua kali."
        antag = "Lawan (48), kemeja gelap rapi tanpa dasi, arloji perak, berbicara pelan sambil menutup jalan keluar."

    return {
        "id": f"cmb-{genre[:2]}-{lang}-{idx + 1:02d}",
        "genre": genre,
        "language": lang,
        "title": title,
        "logline": logline,
        "hook_audio": hook_audio,
        "hook_visual": hook_visual,
        "premise_lines": premise,
        "char_protagonist": protag,
        "char_antagonist": antag,
        "sets": [setting],
        "episode_arc": _build_episode_arc(episodes, lang, anom, twist),
        "rubric": rubric,
        "rubric_avg": compute_rubric_average(rubric),
    }


def generate_topics(
    genre: str | None = None,
    count: int = 1,
    seed: int | None = None,
    lang: str = "id",
    episodes: int = 3,
    combinatorial: bool = False,
) -> list[dict[str, Any]]:
    """Generate high-retention microdrama topics with optional seed, language, arc, and combinatorial mode."""
    if count < 1:
        raise ValueError("Jumlah --count minimal 1.")
    lang_norm = (lang or "id").strip().lower()
    if lang_norm not in {"id", "en"}:
        raise ValueError(f"Bahasa tidak dikenal: '{lang}'. Pilihan: id, en")

    rng = random.Random(seed)
    g_resolved = genre.strip().lower() if genre else None
    if g_resolved and g_resolved not in GENRE_CATALOG:
        raise ValueError(f"Genre tidak dikenal: '{genre}'. Pilihan: {', '.join(list_genres())}")

    if combinatorial or lang_norm == "en":
        genres_list = [g_resolved] if g_resolved else list_genres()
        return [
            _synthesize_combinatorial_topic(genres_list[i % len(genres_list)], i, rng, lang_norm, episodes)
            for i in range(count)
        ]

    pool: list[dict[str, Any]] = []
    if g_resolved:
        pool = list(GENRE_CATALOG[g_resolved])
    else:
        for items in GENRE_CATALOG.values():
            pool.extend(items)

    selected: list[dict[str, Any]] = []
    shuffled = list(pool)
    rng.shuffle(shuffled)
    for i in range(count):
        base = dict(shuffled[i % len(shuffled)])
        base["language"] = "id"
        base["premise_lines"] = list(base["premise_lines"])
        base["sets"] = list(base["sets"])
        base["rubric"] = dict(base["rubric"])
        if i >= len(shuffled):
            twist = _REMIX_TWISTS[(i - len(shuffled)) % len(_REMIX_TWISTS)]
            base["id"] = f"{base['id']}-r{i + 1}"
            base["title"] = f"{base['title']} — Jalur {i + 1}"
            base["premise_lines"][2] = f"Krisis: Dalam hitungan detik, terungkap bahwa {twist}."
        base["episode_arc"] = _build_episode_arc(
            episodes, "id", base["premise_lines"][1].replace("Pemicu: ", ""), _REMIX_TWISTS[i % len(_REMIX_TWISTS)]
        )
        base["rubric_avg"] = compute_rubric_average(base["rubric"])
        selected.append(base)
    return selected


def format_topic_markdown(topic: dict[str, Any]) -> str:
    """Format topic as structured markdown ready for brief.md / konsep.md."""
    lines: list[str] = [
        f"### {topic['title']} (`{topic['id']}`)",
        f"**Logline:** {topic['logline']}",
        "",
        f"- **Hook Audio (0-3s):** {topic['hook_audio']}",
        f"- **Hook Visual (0-3s):** {topic['hook_visual']}",
        "- **Premis 3 Baris:**",
    ]
    for p in topic["premise_lines"]:
        lines.append(f"  - {p}")
    lines.extend([
        f"- **Tokoh Utama:** {topic['char_protagonist']}",
        f"- **Lawan / Antagonis:** {topic['char_antagonist']}",
        f"- **Set Lokasi Utama:** {', '.join(topic['sets'])}",
        f"- **Skor Rubrik Standar:** Hook {topic['rubric']['hook']}/5 · Spesifik {topic['rubric']['spesifik']}/5 · "
        f"Detail Meleset {topic['rubric']['detail_meleset']}/5 · Dialog {topic['rubric']['dialog']}/5 · "
        f"Diam {topic['rubric']['diam']}/5 · Tanam & Bayar {topic['rubric']['tanam_bayar']}/5 · Akhir {topic['rubric']['akhir']}/5",
    ])
    if topic.get("episode_arc"):
        lines.append("- **Kerangka Arc Episode:**")
        for item in topic["episode_arc"]:
            lines.append(f"  - Ep {item['episode']:02d}: {item['beat']} (Cliffhanger: {item['cliffhanger']})")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Microdrama v4.0 Automated Topic & Concept Premise Generator")
    parser.add_argument("--genre", choices=list_genres(), default=None, help="Filter genre tema microdrama")
    parser.add_argument("--count", type=int, default=1, help="Jumlah topic yang dibuat (default: 1)")
    parser.add_argument("--seed", type=int, default=None, help="Seed acak opsional untuk hasil deterministik")
    parser.add_argument("--lang", choices=("id", "en"), default="id", help="Bahasa keluaran (id atau en)")
    parser.add_argument("--episodes", type=int, default=3, help="Jumlah episode untuk kerangka arc")
    parser.add_argument("--combinatorial", action="store_true", help="Aktifkan mesin kombinatorial ide baru")
    parser.add_argument("--list-genres", action="store_true", help="Daftar genre tema yang tersedia")
    parser.add_argument("--json", dest="output_json", action="store_true", help="Output dalam format JSON")

    args = parser.parse_args(argv)

    if args.list_genres:
        if args.output_json:
            print(json.dumps({"genres": list_genres()}, indent=2))
        else:
            print("Genre tema microdrama yang tersedia:")
            for g in list_genres():
                count = len(GENRE_CATALOG[g])
                print(f"  - {g} ({count} premis dasar + mesin kombinatorial)")
        return 0

    try:
        topics = generate_topics(
            genre=args.genre,
            count=args.count,
            seed=args.seed,
            lang=args.lang,
            episodes=args.episodes,
            combinatorial=args.combinatorial,
        )
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    if args.output_json:
        print(json.dumps({"count": len(topics), "topics": topics}, indent=2, ensure_ascii=False))
    else:
        print(f"=== {len(topics)} TOPIC MICRODRAMA OTOMATIS (Presisi 7-Gerbang) ===")
        print()
        for i, t in enumerate(topics, 1):
            print(f"[{i}] {format_topic_markdown(t)}")
            print("-" * 60)
            print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
