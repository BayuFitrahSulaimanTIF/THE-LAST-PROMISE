import pygame

MAP_ROUTE = ["desa", "hutan", "sungai", "goa"]
NEXT_MAP = {"desa": "hutan", "hutan": "sungai", "sungai": "goa", "goa": None}

MAP_INFO = {
    "desa": {
        "label": "DESA GREENDALE",
        "quest": "Habisi monster yang menyerbu desa",
        "intro_title": "Desa Greendale",
        "entry": (820, 520),
        "exit": pygame.Rect(1505, 170, 167, 260),
        "exit_label": "HUTAN SUNYI",
        "exit_prompt": "Ikuti jalan kanan menuju Hutan Sunyi",
        "spawn_rect": pygame.Rect(160, 150, 1350, 650),
        "count": 7,
    },
    "hutan": {
        "label": "HUTAN SUNYI",
        "quest": "Telusuri hutan dan kalahkan monster liar",
        "intro_title": "Hutan Sunyi",
        "entry": (835, 850),
        "exit": pygame.Rect(760, 0, 210, 115),
        "exit_label": "TEPI SUNGAI",
        "exit_prompt": "Ikuti jalan atas menuju Tepi Sungai",
        "spawn_rect": pygame.Rect(180, 150, 1310, 690),
        "count": 7,
    },
    "sungai": {
        "label": "TEPI SUNGAI",
        "quest": "Bersihkan sungai dan cari jalan ke gua",
        "intro_title": "Tepi Sungai",
        "entry": (875, 850),
        "exit": pygame.Rect(1340, 0, 250, 125),
        "exit_label": "GUA PURBA",
        "exit_prompt": "Naiki jalan kanan-atas menuju Gua Purba",
        "spawn_rect": pygame.Rect(210, 145, 1260, 690),
        "count": 8,
    },
    "goa": {
        "label": "GUA PURBA",
        "quest": "Masuki gua dan hentikan sumber serangan",
        "intro_title": "Gua Purba",
        "entry": (835, 835),
        "exit": pygame.Rect(0, 0, 0, 0),
        "exit_label": "SELESAI",
        "exit_prompt": "",
        "spawn_rect": pygame.Rect(180, 165, 1285, 640),
        "count": 9,
    },
}

STORY = {
    "intro": [
        {"speaker": "Narator", "portrait": "ardan_pose_3", "side": "left", "text": "Pagi yang tenang di Desa Greendale pecah oleh suara teriakan. Monster muncul dari arah hutan, sungai, dan gua purba."},
        {"speaker": "Penjaga Desa", "portrait": "ardan", "side": "right", "text": "Ardan, desa sedang diserbu. Sebelum kau pergi, dengarkan baik-baik: habisi monster di desa, lalu cari jalan menuju hutan."},
        {"speaker": "Ardan", "portrait": "ardan_pose_0", "side": "left", "text": "Aku akan membersihkan desa dulu. Setelah itu aku menyusuri hutan, sungai, dan gua sampai sumber serangan ini ditemukan."},
        {"speaker": "Sistem", "portrait": "ardan_pose_1", "side": "left", "text": "Kontrol: WASD/Arrow untuk bergerak, SHIFT untuk lari, SPACE untuk menyerang. Karakter baru bisa digerakkan setelah cerita pembuka ini selesai."},
    ],
    "hutan": [
        {"speaker": "Ardan", "portrait": "ardan_pose_2", "side": "left", "text": "Jalan desa membawaku ke Hutan Sunyi. Jejak kaki monster masih baru. Aku harus tetap bergerak dan membersihkan area ini."},
    ],
    "sungai": [
        {"speaker": "Ardan", "portrait": "ardan_pose_0", "side": "left", "text": "Suara air sungai menutupi langkah para monster. Kalau jejak ini benar, jalan ke gua ada di balik tepian ini."},
    ],
    "goa": [
        {"speaker": "Ardan", "portrait": "ardan_pose_3", "side": "left", "text": "Udara di dalam gua terasa berat. Sumber serangan pasti berada di sini. Ini bagian terakhir dari janji yang harus kutepati."},
    ],
    "ending": [
        {"speaker": "Narator", "portrait": "ardan_pose_1", "side": "left", "text": "Setelah monster terakhir runtuh, gua kembali sunyi. Desa Greendale selamat untuk hari ini."},
        {"speaker": "Ardan", "portrait": "ardan_pose_0", "side": "left", "text": "Perjalanan ini baru permulaan. Tapi setidaknya, janji terakhir untuk melindungi desa sudah kutepati."},
    ],
}
