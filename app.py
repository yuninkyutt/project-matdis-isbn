"""
SPLIT BILL PINTAR
Project Matematika Diskrit - Graf Berarah Berbobot

Menghitung patungan, lalu meringkas utang-piutang menjadi transfer sesedikit mungkin.

CARA MENJALANKAN DI VS CODE:
  1. Buka file ini di VS Code (pastikan ekstensi "Python" sudah terpasang).
  2. Klik tombol segitiga "Run Python File" di kanan atas,
     atau buka Terminal lalu ketik:  python split_bill.py
  3. Browser terbuka otomatis di http://localhost:8000
  4. Untuk mematikan, klik di Terminal lalu tekan Ctrl+C.
Tidak perlu install library apa pun dan tidak perlu internet.

IDE MATEMATIKANYA:
  - Setiap orang = simpul (vertex), setiap utang = sisi berarah (edge) dari yang
    berutang ke yang membayari, bobotnya = jumlah uang.
  - Saldo simpul v = total bobot sisi masuk - total bobot sisi keluar
                   = yang sudah dibayar - bagiannya sendiri.
  - Jumlah semua saldo selalu 0.
  - Algoritma greedy: pasangkan orang dengan saldo paling negatif ke orang dengan
    saldo paling positif, ulangi sampai semua saldo 0. Untuk n orang, hasilnya
    paling banyak n - 1 transfer.
"""

import html
import json
import math
import socket
import threading
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

NAMA = "Qurrota A'yunin"
NIM = "F1E126053"
KELAS = "R-002"
PORT = 8000

# Data disimpan selama program berjalan (hilang kalau program ditutup)
teman = []      # contoh: ["Ayu", "Bima"]
belanja = []    # contoh: [{"ket": "Bakso", "jumlah": 50000, "bayar": "Ayu", "bagi": ["Ayu", "Bima"]}]
kunci_data = threading.Lock()


# ================================================================
# BAGIAN 1 : PERHITUNGAN (GRAF BERARAH BERBOBOT)
# ================================================================
def bagian(b):
    """Bagi rata dalam rupiah bulat. Sisa pembagian diberikan 1 rupiah ke orang pertama, dst."""
    k = len(b["bagi"])
    dasar = b["jumlah"] // k
    sisa = b["jumlah"] - dasar * k
    return [(nama, dasar + (1 if i < sisa else 0)) for i, nama in enumerate(b["bagi"])]


def graf_awal():
    """Sisi (yang berutang -> yang membayari). Utang dua arah antar pasangan saling dikurangi."""
    w = {}
    for b in belanja:
        for nama, x in bagian(b):
            if nama == b["bayar"]:
                continue
            maju, balik = (nama, b["bayar"]), (b["bayar"], nama)
            if w.get(balik, 0) > 0:
                d = min(w[balik], x)
                w[balik] -= d
                if x > d:
                    w[maju] = w.get(maju, 0) + x - d
            else:
                w[maju] = w.get(maju, 0) + x
    return [{"dari": a, "ke": b, "x": x} for (a, b), x in w.items() if x > 0]


def hitung_saldo():
    saldo = {t: {"bayar": 0, "porsi": 0} for t in teman}
    for b in belanja:
        if b["bayar"] in saldo:
            saldo[b["bayar"]]["bayar"] += b["jumlah"]
        for nama, x in bagian(b):
            if nama in saldo:
                saldo[nama]["porsi"] += x
    return saldo


def sederhanakan(saldo):
    """Greedy: yang paling berutang membayar ke yang paling berpiutang."""
    utang, piutang = [], []
    for nama, v in saldo.items():
        net = v["bayar"] - v["porsi"]
        if net < 0:
            utang.append([nama, -net])
        elif net > 0:
            piutang.append([nama, net])
    hasil = []
    while utang and piutang:
        utang.sort(key=lambda a: -a[1])
        piutang.sort(key=lambda a: -a[1])
        u, p = utang[0], piutang[0]
        x = min(u[1], p[1])
        hasil.append({"dari": u[0], "ke": p[0], "x": x})
        u[1] -= x
        p[1] -= x
        if u[1] == 0:
            utang.pop(0)
        if p[1] == 0:
            piutang.pop(0)
    return hasil


# ================================================================
# BAGIAN 2 : TAMPILAN WEBSITE
# ================================================================
CSS = """/* Layout: satu kolom; input (teman & pengeluaran) di atas, hasil (saldo, transfer, graf) di bawah */
:root{--latar:#f7efe6;--latar2:#f3e6d8;--cahaya:rgba(255,226,170,.55);--kertas:#fffaf4;--isian:#ffffff;--kayu:#d9b48a;--kayu-tua:#b98a5e;
  --rose:#cf9a9c;--rose-tua:#a8686c;--tombol-teks:#ffffff;--sage:#8fa585;--sage-muda:#eef1e8;--sage-teks:#5c6b52;--teks:#4e4037;--redup:#8f7f72;
  --garis:#eadccd;--rumus:#f8efe4;--fokus:#f4e1df;--plus:#5f8a5a;--minus:#b8565c;--meja1:#e6c9a5;--meja2:#d6b089;--meja-garis:#c99f74;--meja-teks:#6b5240;
  --font-judul:'Cormorant Garamond',Georgia,serif;--font-isi:'Nunito','Segoe UI',Arial,sans-serif;--font-ketik:'Courier Prime','Courier New',monospace}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--latar:#2a211c;--latar2:#231b17;--cahaya:rgba(255,190,110,.14);--kertas:#332821;
  --isian:#2c231e;--kayu:#a47d57;--kayu-tua:#c49a6e;--rose:#c98f92;--rose-tua:#e3a9ab;--tombol-teks:#2a211c;--sage:#9fb594;--sage-muda:#3a3f33;
  --sage-teks:#c9d3bd;--teks:#f0e4d8;--redup:#b9a797;--garis:#4a3c33;--rumus:#3a2e26;--fokus:#5a3d3e;--plus:#9ccf95;--minus:#ef9a9f;--meja1:#6b4e36;
  --meja2:#5a412d;--meja-garis:#7d5c40;--meja-teks:#f0dcc6;color-scheme:dark}}
:root[data-theme="dark"]{--latar:#2a211c;--latar2:#231b17;--cahaya:rgba(255,190,110,.14);--kertas:#332821;--isian:#2c231e;--kayu:#a47d57;
  --kayu-tua:#c49a6e;--rose:#c98f92;--rose-tua:#e3a9ab;--tombol-teks:#2a211c;--sage:#9fb594;--sage-muda:#3a3f33;--sage-teks:#c9d3bd;--teks:#f0e4d8;
  --redup:#b9a797;--garis:#4a3c33;--rumus:#3a2e26;--fokus:#5a3d3e;--plus:#9ccf95;--minus:#ef9a9f;--meja1:#6b4e36;--meja2:#5a412d;--meja-garis:#7d5c40;
  --meja-teks:#f0dcc6;color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;font-family:var(--font-isi);color:var(--teks);line-height:1.6;min-height:100vh;background-color:var(--latar);
  background-image:radial-gradient(circle at 8% 0%,var(--cahaya),transparent 40%),linear-gradient(180deg,var(--latar) 0%,var(--latar2) 100%)}
.isi{max-width:900px;margin:auto;padding-block:40px 30px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
header{text-align:center;margin-bottom:6px}
h1{font-family:var(--font-judul);font-weight:600;font-size:2.6rem;color:var(--rose-tua);margin:0;text-wrap:balance}
.sub{font-family:var(--font-ketik);color:var(--redup);margin:4px 0 0;font-size:.95rem}
h2{font-family:var(--font-judul);font-weight:700;color:var(--rose-tua);font-size:1.5rem;margin:0 0 10px;text-wrap:balance}
h3{font-size:1rem;margin:18px 0 8px}
.kotak{position:relative;background:var(--kertas);border:1px solid var(--garis);border-radius:6px;padding:26px 22px 20px;margin:30px 0;
  box-shadow:0 10px 24px -14px rgba(120,85,55,.35);min-width:0}
.kotak::before{content:"";position:absolute;top:-9px;left:50%;width:18px;height:18px;margin-left:-9px;border-radius:50%;
  background:radial-gradient(circle at 35% 35%,#ecd2b4,var(--kayu-tua));box-shadow:0 2px 3px rgba(0,0,0,.18)}
.dua{display:grid;grid-template-columns:1fr 1fr;gap:22px}.dua>.kotak{margin:30px 0 0}
label{display:block;font-weight:700;font-size:.88rem;margin:10px 0 4px}
input,select{width:100%;padding:10px 12px;font-size:16px;font-family:inherit;border:1px solid var(--garis);border-radius:10px;background:var(--isian);color:var(--teks);outline:none}
input:focus,select:focus{border-color:var(--rose);box-shadow:0 0 0 3px var(--fokus)}
.baris{display:flex;gap:8px}.baris>*{min-width:0}
button{padding:10px 18px;font-size:15px;font-weight:700;font-family:inherit;background:var(--rose);color:var(--tombol-teks);border:0;border-radius:10px;cursor:pointer;white-space:nowrap}
button:hover{background:var(--rose-tua)}
button:focus-visible,.cek input:focus-visible+span{outline:2px solid var(--rose-tua);outline-offset:2px}
button.kecil{padding:2px 9px;font-size:13px;background:transparent;color:var(--redup);border:1px solid var(--garis)}
button.kecil:hover{color:var(--minus);border-color:var(--minus);background:transparent}
button.kedua{background:transparent;color:var(--rose-tua);border:1px solid var(--rose)}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
.chip{display:inline-flex;align-items:center;gap:6px;background:var(--isian);border:1px solid var(--garis);border-radius:999px;padding:4px 6px 4px 12px}
.chip button{padding:0 7px;font-size:14px;background:transparent;color:var(--redup);border-radius:999px}
.chip button:hover{color:var(--minus);background:transparent}
.cek{display:inline-flex;align-items:center;margin:4px 8px 0 0;cursor:pointer}
.cek input{position:absolute;opacity:0;width:1px;height:1px}
.cek span{border:1px solid var(--garis);border-radius:999px;padding:3px 12px;background:var(--isian);font-size:14px}
.cek input:checked+span{background:var(--sage-muda);border-color:var(--sage);color:var(--sage-teks);font-weight:700}
.tabel{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
td,th{padding:8px 6px;text-align:left;border-bottom:1px solid var(--garis);vertical-align:top}
th{background:var(--sage-muda);color:var(--sage-teks);font-size:.9rem}
td.angka,th.angka{text-align:right;white-space:nowrap}
.plus{color:var(--plus);font-weight:700}.minus{color:var(--minus);font-weight:700}
.redup{color:var(--redup);font-size:.88rem}
.ringkas{display:flex;flex-wrap:wrap;gap:12px;margin:4px 0 14px}
.ringkas div{flex:1 1 140px;background:var(--rumus);border-radius:8px;padding:10px 14px}
.ringkas b{display:block;font-size:1.5rem;font-variant-numeric:tabular-nums;color:var(--rose-tua)}
.transfer{list-style:none;padding:0;margin:0}
.transfer li{display:flex;justify-content:space-between;gap:10px;align-items:center;background:var(--isian);border:1px solid var(--garis);border-left:4px solid var(--kayu);
  border-radius:8px;padding:10px 14px;margin-top:8px}
.transfer .jumlah{font-weight:700;font-variant-numeric:tabular-nums;white-space:nowrap}
.tab{display:inline-flex;border:1px solid var(--garis);border-radius:10px;overflow:hidden;margin-bottom:10px}
.tab button{border-radius:0;background:transparent;color:var(--teks);font-weight:700}
.tab button[aria-pressed="true"]{background:var(--rose);color:var(--tombol-teks)}
.graf{width:100%;max-width:520px;display:block;margin:auto}
.rumus{background:var(--rumus);border-left:4px solid var(--kayu);border-radius:4px;padding:10px 14px;margin:10px 0 0}
.salah{color:var(--minus);font-weight:700;font-size:.9rem;min-height:1.2em;margin:6px 0 0}
footer{margin-top:40px;padding-block:22px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));
  text-align:center;font-size:13px;color:var(--meja-teks);background:linear-gradient(180deg,var(--meja1),var(--meja2));border-top:3px solid var(--meja-garis)}
footer .moto{font-family:var(--font-ketik);font-size:14px;margin-bottom:4px}
@media (max-width:700px){.dua{grid-template-columns:1fr}h1{font-size:2.1rem}}"""

e = lambda s: html.escape(str(s))


def rp(n):
    return "Rp " + f"{round(n):,}".replace(",", ".")


def gambar_graf(sisi, saldo):
    """Gambar graf sebagai SVG: simpul di lingkaran, sisi berupa panah berlabel."""
    W, H, R, r = 520, 420, 150, 30
    cx, cy, n = W / 2, H / 2, len(teman)
    pos = {}
    for i, t in enumerate(teman):
        a = -math.pi / 2 + 2 * math.pi * i / max(n, 1)
        pos[t] = (cx + R * math.cos(a), cy + R * math.sin(a))
    svg = ['<defs><marker id="panah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
           'orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" style="fill:var(--kayu-tua)"/></marker></defs>']
    for s in sisi:
        (x1, y1), (x2, y2) = pos[s["dari"]], pos[s["ke"]]
        dx, dy = x2 - x1, y2 - y1
        d = math.hypot(dx, dy) or 1
        ax, ay = x1 + dx / d * r, y1 + dy / d * r
        bx, by = x2 - dx / d * (r + 4), y2 - dy / d * (r + 4)
        mx, my = (ax + bx) / 2 - dy / d * 12, (ay + by) / 2 + dx / d * 12
        label = rp(s["x"]).replace("Rp ", "")
        lebar = len(label) * 7.2 + 12
        svg.append(f'<line x1="{ax:.1f}" y1="{ay:.1f}" x2="{bx:.1f}" y2="{by:.1f}" style="stroke:var(--kayu-tua);stroke-width:2" marker-end="url(#panah)"/>'
                   f'<rect x="{mx - lebar / 2:.1f}" y="{my - 11:.1f}" width="{lebar:.1f}" height="20" rx="6" style="fill:var(--kertas);stroke:var(--garis)"/>'
                   f'<text x="{mx:.1f}" y="{my + 4:.1f}" text-anchor="middle" style="fill:var(--teks);font-size:12px;font-weight:700">{label}</text>')
    for t in teman:
        x, y = pos[t]
        net = saldo[t]["bayar"] - saldo[t]["porsi"]
        isi = "var(--sage-muda)" if net > 0 else "var(--fokus)" if net < 0 else "var(--isian)"
        tepi = "var(--sage)" if net > 0 else "var(--rose)" if net < 0 else "var(--garis)"
        nama = t if len(t) <= 7 else t[:6] + "…"
        svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" style="fill:{isi};stroke:{tepi};stroke-width:2"/>'
                   f'<text x="{x:.1f}" y="{y + 5:.1f}" text-anchor="middle" style="fill:var(--teks);font-size:13px;font-weight:700">{e(nama)}</text>')
    if not teman:
        svg.append(f'<text x="{cx}" y="{cy}" text-anchor="middle" style="fill:var(--redup);font-size:14px">Graf muncul setelah ada nama teman</text>')
    return f'<svg class="graf" viewBox="0 0 {W} {H}" role="img" aria-label="Graf utang piutang">{"".join(svg)}</svg>'


def halaman(mode="akhir", salah_teman="", salah_beli=""):
    saldo = hitung_saldo()
    awal = graf_awal()
    akhir = sederhanakan(saldo)

    if teman:
        chips = "".join(f'<span class="chip">{e(t)}<form method="post" action="/teman/hapus"><input type="hidden" name="nama" value="{e(t)}">'
                        f'<button aria-label="Hapus {e(t)}">×</button></form></span>' for t in teman)
        pilihan_bayar = "".join(f"<option>{e(t)}</option>" for t in teman)
        pilihan_bagi = "".join(f'<label class="cek"><input type="checkbox" name="bagi" checked value="{e(t)}"><span>{e(t)}</span></label>' for t in teman)
    else:
        chips = '<span class="redup">Belum ada nama. Mulai dari namamu sendiri.</span>'
        pilihan_bayar = ""
        pilihan_bagi = '<span class="redup">Tambahkan nama teman dulu di kotak sebelah.</span>'

    if belanja:
        baris_beli = "".join(
            f'<tr><td>{e(b["ket"])}</td><td>{e(b["bayar"])}</td>'
            f'<td class="redup">{"semua" if len(b["bagi"]) == len(teman) else e(", ".join(b["bagi"]))}</td>'
            f'<td class="angka">{rp(b["jumlah"])}</td><td><form method="post" action="/belanja/hapus">'
            f'<input type="hidden" name="i" value="{i}"><button class="kecil">hapus</button></form></td></tr>'
            for i, b in enumerate(belanja))
        total = "Total pengeluaran: " + rp(sum(b["jumlah"] for b in belanja))
    else:
        baris_beli = '<tr><td colspan="5" class="redup">Belum ada pengeluaran. Catat yang pertama di atas.</td></tr>'
        total = ""

    if akhir:
        daftar_tf = "".join(f'<li><span><b>{e(t["dari"])}</b> → transfer ke <b>{e(t["ke"])}</b></span>'
                            f'<span class="jumlah">{rp(t["x"])}</span></li>' for t in akhir)
    else:
        daftar_tf = ("<li><span>Semua sudah impas, nggak ada yang perlu transfer ✨</span></li>" if belanja
                     else "<li><span>Hasil muncul setelah ada pengeluaran yang dicatat.</span></li>")

    if teman:
        baris_saldo = ""
        for t in teman:
            v = saldo[t]
            net = v["bayar"] - v["porsi"]
            kelas = "plus" if net > 0 else "minus" if net < 0 else ""
            tanda = "+" if net > 0 else "−" if net < 0 else ""
            baris_saldo += (f'<tr><td>{e(t)}</td><td class="angka">{rp(v["bayar"])}</td><td class="angka">{rp(v["porsi"])}</td>'
                            f'<td class="angka {kelas}">{tanda}{rp(abs(net))}</td></tr>')
    else:
        baris_saldo = '<tr><td colspan="4" class="redup">Belum ada data.</td></tr>'

    ringkasan = "💸 Split bill\n" + ("\n".join(f'{t["dari"]} → {t["ke"]}: {rp(t["x"])}' for t in akhir) if akhir else "Semua sudah impas") \
        + "\n\n(dihitung pakai Split Bill Pintar)"
    graf = gambar_graf(awal if mode == "awal" else akhir, saldo)

    return f"""<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Split Bill Pintar</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@600;700&family=Courier+Prime&family=Nunito:wght@400;700&display=swap">
<style>{CSS}
.chip form{{display:inline;margin:0}}td form{{margin:0}}.tab a{{padding:10px 18px;font-weight:700;color:var(--teks);text-decoration:none}}
.tab a[aria-current="true"]{{background:var(--rose);color:var(--tombol-teks)}}</style></head><body>
<div class="isi">
<header><h1>Split Bill Pintar 💸</h1><p class="sub">patungan beres, transfernya sesedikit mungkin ♡</p></header>

<div class="dua">
  <div class="kotak"><h2>1. Siapa saja yang ikut?</h2>
    <form method="post" action="/teman/tambah" class="baris"><input name="nama" placeholder="contoh: Ayu" autocomplete="off" aria-label="Nama teman" required>
    <button>Tambah</button></form>
    <p class="salah">{e(salah_teman)}</p>
    <div class="chips">{chips}</div>
  </div>

  <form class="kotak" method="post" action="/belanja/tambah"><h2>2. Catat pengeluaran</h2>
    <label for="ket">Untuk apa?</label><input id="ket" name="ket" placeholder="contoh: makan bakso" autocomplete="off">
    <div class="baris">
      <div style="flex:1"><label for="jumlah">Jumlah (Rp)</label><input id="jumlah" name="jumlah" type="number" min="1" step="1" inputmode="numeric" placeholder="150000"></div>
      <div style="flex:1"><label for="pembayar">Dibayar oleh</label><select id="pembayar" name="bayar">{pilihan_bayar}</select></div>
    </div>
    <label>Dibagi untuk</label><div>{pilihan_bagi}</div>
    <p class="salah">{e(salah_beli)}</p>
    <button>Catat</button>
  </form>
</div>

<div class="kotak"><h2>Daftar pengeluaran</h2>
  <div class="tabel"><table><thead><tr><th>Keterangan</th><th>Dibayar</th><th>Dibagi untuk</th><th class="angka">Jumlah</th><th></th></tr></thead>
  <tbody>{baris_beli}</tbody></table></div>
  <p class="redup">{total}</p>
  <form method="post" action="/reset"><button class="kecil">Mulai dari awal (hapus semua data)</button></form>
</div>

<div class="kotak"><h2>3. Hasil: siapa transfer ke siapa</h2>
  <div class="ringkas">
    <div>Transfer kalau dihitung biasa<b>{len(awal)}</b></div>
    <div>Transfer setelah disederhanakan<b>{len(akhir)}</b></div>
  </div>
  <ul class="transfer">{daftar_tf}</ul>
  <p style="margin-top:14px"><button type="button" class="kedua" id="salin">Salin buat dikirim ke grup</button></p>

  <h3>Saldo tiap orang</h3>
  <div class="tabel"><table><thead><tr><th>Nama</th><th class="angka">Sudah bayar</th><th class="angka">Bagiannya</th><th class="angka">Saldo</th></tr></thead>
  <tbody>{baris_saldo}</tbody></table></div>
  <p class="redup">Saldo positif = menerima uang, saldo negatif = harus transfer. Jumlah semua saldo selalu 0.</p>
</div>

<div class="kotak" id="graf"><h2>Graf utang-piutang</h2>
  <div class="tab">
    <a href="/?graf=awal#graf" aria-current="{str(mode == 'awal').lower()}">Sebelum</a>
    <a href="/?graf=akhir#graf" aria-current="{str(mode != 'awal').lower()}">Sesudah disederhanakan</a>
  </div>
  {graf}
  <div class="rumus">
    <b>Matematika diskritnya:</b> setiap orang adalah <b>simpul</b>, setiap utang adalah <b>sisi berarah</b> dari yang berutang ke yang dibayari,
    dengan <b>bobot</b> = jumlah uang.<br>
    Saldo simpul v = (total bobot sisi masuk) − (total bobot sisi keluar).<br>
    Program memasangkan orang dengan saldo paling negatif ke orang dengan saldo paling positif berulang-ulang (algoritma greedy),
    sehingga untuk n orang transfernya paling banyak <b>n − 1</b>.
  </div>
</div>
</div>
<footer><div class="moto">good things take time ♡</div>{e(NAMA)} · {e(NIM)} · {e(KELAS)} · Project Matematika Diskrit</footer>
<script>
const ringkasan = {json.dumps(ringkasan).replace("<", "\\u003c")};
document.getElementById("salin").addEventListener("click", function () {{
  const t = this;
  const ok = () => {{ t.textContent = "Tersalin ✓"; setTimeout(() => t.textContent = "Salin buat dikirim ke grup", 1500); }};
  try {{ navigator.clipboard.writeText(ringkasan).then(ok, () => t.textContent = "Gagal menyalin"); }} catch (_) {{ t.textContent = "Gagal menyalin"; }}
}});
</script>
</body></html>"""


# ================================================================
# BAGIAN 3 : SERVER
# ================================================================
class Server(BaseHTTPRequestHandler):
    def kirim(self, isi):
        data = isi.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def pindah(self, alamat="/"):
        """Setelah form dikirim, kembali ke halaman utama (supaya refresh tidak mengirim ulang)."""
        self.send_response(303)
        self.send_header("Location", alamat)
        self.end_headers()

    def do_GET(self):
        alamat = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(alamat.query)
        if alamat.path != "/":
            self.send_error(404)
            return
        with kunci_data:
            self.kirim(halaman(mode=q.get("graf", ["akhir"])[0],
                               salah_teman=q.get("salah_teman", [""])[0], salah_beli=q.get("salah_beli", [""])[0]))

    def do_POST(self):
        panjang = int(self.headers.get("Content-Length", 0))
        data = urllib.parse.parse_qs(self.rfile.read(panjang).decode("utf-8"))
        ambil = lambda k: data.get(k, [""])[0].strip()
        salah = lambda kunci, teks: self.pindah("/?" + urllib.parse.urlencode({kunci: teks}))

        with kunci_data:
            if self.path == "/teman/tambah":
                nama = ambil("nama")
                if not nama:
                    return salah("salah_teman", "Nama tidak boleh kosong.")
                if any(t.lower() == nama.lower() for t in teman):
                    return salah("salah_teman", "Nama itu sudah ada.")
                teman.append(nama)

            elif self.path == "/teman/hapus":
                nama = ambil("nama")
                if any(b["bayar"] == nama or nama in b["bagi"] for b in belanja):
                    return salah("salah_teman", f"{nama} masih tercatat di pengeluaran. Hapus pengeluarannya dulu.")
                if nama in teman:
                    teman.remove(nama)

            elif self.path == "/belanja/tambah":
                ket = ambil("ket") or "Pengeluaran"
                bayar = ambil("bayar")
                bagi = [n for n in data.get("bagi", []) if n in teman]
                try:
                    jumlah = round(float(ambil("jumlah")))
                except ValueError:
                    jumlah = 0
                if not teman:
                    return salah("salah_beli", "Tambahkan teman dulu.")
                if jumlah <= 0:
                    return salah("salah_beli", "Isi jumlah uangnya dulu.")
                if not bagi:
                    return salah("salah_beli", "Pilih minimal satu orang yang ikut menanggung.")
                if bayar not in teman:
                    return salah("salah_beli", "Pilih siapa yang membayar.")
                belanja.append({"ket": ket, "jumlah": jumlah, "bayar": bayar, "bagi": bagi})

            elif self.path == "/belanja/hapus":
                try:
                    belanja.pop(int(ambil("i")))
                except (ValueError, IndexError):
                    pass

            elif self.path == "/reset":
                teman.clear()
                belanja.clear()

        self.pindah("/")

    def log_message(self, *args):
        pass


def ip_laptop():
    """Alamat laptop di WiFi, supaya website bisa dibuka dari HP."""
    try:
        sk = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sk.connect(("8.8.8.8", 80))
        ip = sk.getsockname()[0]
        sk.close()
        return ip
    except OSError:
        return None


if __name__ == "__main__":
    ip = ip_laptop()
    print("Split Bill Pintar berjalan!")
    print("  Di laptop ini : http://localhost:" + str(PORT))
    if ip:
        print("  Di HP (WiFi sama dengan laptop): http://" + ip + ":" + str(PORT))
    print("Untuk mematikan, tekan Ctrl+C di Terminal.")
    threading.Timer(1, lambda: webbrowser.open("http://localhost:" + str(PORT))).start()
    try:
        ThreadingHTTPServer(("0.0.0.0", PORT), Server).serve_forever()
    except KeyboardInterrupt:
        print("\nProgram dihentikan.")
