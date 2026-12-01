(function(){
  "use strict";
  const $ = (id) => document.getElementById(id);

  // =========================================================================
  // SKEMA 8 JENIS DOKUMEN
  // =========================================================================
  const SCHEMAS = {
    skak: {
      cat: "akademik", code: "SKAK", label: "Surat Keterangan Aktif Kuliah",
      desc: "Surat keterangan resmi status mahasiswa aktif untuk beasiswa, BPJS, atau administrasi.",
      sections: [
        { title: "Data Mahasiswa", cols: 2, fields: [
          { k: "nama", lb: "Nama Lengkap", req: true, def: "Ahmad Rizky Pratama" },
          { k: "nim", lb: "NIM", req: true, def: "202201340018" },
          { k: "program_studi", lb: "Program Studi", def: "Sistem Informasi" },
          { k: "fakultas", lb: "Fakultas", def: "Sains & Teknologi" },
          { k: "semester", lb: "Semester", def: "Semester 6 (Enam)" },
          { k: "tahun_akademik", lb: "Tahun Akademik", def: "2025/2026" },
        ]},
        { title: "Keterangan & Penerbitan", cols: 2, fields: [
          { k: "keperluan", lb: "Keperluan Surat", span: 2, def: "pengajuan beasiswa prestasi akademik" },
          { k: "kota", lb: "Kota Terbit", def: "Palembang" },
        ]}
      ]
    },
    transkrip: {
      cat: "akademik", code: "TRK", label: "Transkrip Nilai Akademik",
      desc: "Daftar nilai mata kuliah dengan perhitungan total SKS dan IPK otomatis.",
      sections: [
        { title: "Biodata Mahasiswa", cols: 2, fields: [
          { k: "nama", lb: "Nama Lengkap", req: true, def: "Ahmad Rizky Pratama" },
          { k: "nim", lb: "NIM", req: true, def: "202201340018" },
          { k: "program_studi", lb: "Program Studi", def: "Sistem Informasi" },
          { k: "fakultas", lb: "Fakultas", def: "Sains & Teknologi" },
          { k: "angkatan", lb: "Angkatan", def: "2022" },
          { k: "kota", lb: "Kota Terbit", def: "Palembang" },
        ]},
        { title: "Daftar Mata Kuliah", repeater: "mata_kuliah",
          colsDef: [
            { k: "kode", lb: "Kode", w: "74px" },
            { k: "nama", lb: "Mata Kuliah", w: "1fr" },
            { k: "sks", lb: "SKS", w: "54px", type: "number" },
            { k: "nilai", lb: "Nilai", w: "58px" },
            { k: "bobot", lb: "Bobot", w: "62px", type: "number" },
          ],
          defRows: [
            { kode: "SI101", nama: "Algoritma & Pemrograman", sks: 3, nilai: "A", bobot: 4 },
            { kode: "SI102", nama: "Basis Data", sks: 3, nilai: "A", bobot: 4 },
            { kode: "SI201", nama: "Jaringan Komputer", sks: 3, nilai: "B+", bobot: 3.3 },
            { kode: "SI202", nama: "Rekayasa Perangkat Lunak", sks: 3, nilai: "A", bobot: 4 },
            { kode: "SI301", nama: "Kecerdasan Buatan", sks: 3, nilai: "B", bobot: 3 },
          ]
        },
        { title: "Catatan Tambahan", cols: 1, fields: [
          { k: "catatan", lb: "Catatan Akademik (Opsional)", type: "textarea", def: "" },
        ]}
      ]
    },
    kuitansi_akademik: {
      cat: "akademik", code: "KWT-AK", label: "Kuitansi Pembayaran UKT/SPP",
      desc: "Bukti pembayaran akademik resmi lengkap dengan terbilang otomatis & QR.",
      sections: [
        { title: "Rincian Pembayaran Akademik", cols: 2, fields: [
          { k: "diterima_dari", lb: "Diterima Dari (Nama & NIM)", span: 2, req: true, def: "Ahmad Rizky Pratama (NIM 202201340018)" },
          { k: "jumlah", lb: "Jumlah Nominal (Rp)", type: "number", req: true, def: 4500000 },
          { k: "metode", lb: "Metode Pembayaran", def: "Transfer Bank / Virtual Account" },
          { k: "untuk", lb: "Untuk Pembayaran", span: 2, def: "Uang Kuliah Tunggal (UKT) Semester Genap 2025/2026" },
          { k: "no_referensi", lb: "Nomor Referensi / VA", def: "VA-8891-2026" },
          { k: "kota", lb: "Kota Terbit", def: "Palembang" },
        ]}
      ]
    },
    sertifikat: {
      cat: "sertifikat", code: "CERT", label: "Sertifikat Kegiatan / Pelatihan",
      desc: "Sertifikat landscape A4 elegan untuk peserta, pembicara, atau panitia.",
      sections: [
        { title: "Data Penerima", cols: 2, fields: [
          { k: "nama", lb: "Nama Penerima", req: true, def: "Ahmad Rizky Pratama" },
          { k: "peran", lb: "Peran / Predikat", def: "Peserta" },
          { k: "jenis", lb: "Subjudul Sertifikat", def: "Sertifikat Kelulusan" },
          { k: "durasi", lb: "Total Jam Pelatihan (JP)", type: "number", def: 40 },
        ]},
        { title: "Detail Kegiatan", cols: 2, fields: [
          { k: "kegiatan", lb: "Nama Kegiatan / Pelatihan", span: 2, def: "Pelatihan Cloud Infrastructure & DevOps Angkatan VII" },
          { k: "tanggal_mulai", lb: "Tanggal Mulai", type: "date", def: "2026-11-10" },
          { k: "tanggal_selesai", lb: "Tanggal Selesai", type: "date", def: "2026-11-14" },
          { k: "lokasi", lb: "Lokasi Kegiatan", def: "Gedung Inovasi Teknologi, Jakarta" },
          { k: "kota", lb: "Kota Terbit", def: "Jakarta" },
        ]}
      ]
    },
    idcard: {
      cat: "sertifikat", code: "IDC", label: "Kartu Identitas / ID Card",
      desc: "Kartu identitas ukuran CR80 standar (85.6 × 54 mm) siap cetak.",
      sections: [
        { title: "Identitas Pemegang Kartu", cols: 2, fields: [
          { k: "nama", lb: "Nama Lengkap", req: true, def: "Ahmad Rizky Pratama" },
          { k: "peran", lb: "Jabatan / Peran", def: "Cloud Infrastructure Engineer" },
          { k: "id_number", lb: "Nomor ID / Pegawai", def: "EMP-2026-0041" },
          { k: "unit", lb: "Divisi / Unit", def: "Infrastruktur & Operasional" },
          { k: "berlaku_hingga", lb: "Berlaku Hingga", type: "date", def: "2027-12-31" },
          { k: "foto_data_uri", lb: "Foto Pas (3:4)", type: "photo" },
        ]}
      ]
    },
    invoice: {
      cat: "bisnis", code: "INV", label: "Invoice / Faktur Tagihan",
      desc: "Faktur tagihan profesional dengan kalkulasi subtotal, diskon, PPN, & terbilang.",
      sections: [
        { title: "Klien & Jatuh Tempo", cols: 2, fields: [
          { k: "klien", lb: "Nama Klien / Perusahaan", req: true, def: "PT Nusantara Retail Indonesia" },
          { k: "jatuh_tempo", lb: "Tanggal Jatuh Tempo", type: "date", def: "2026-12-15" },
          { k: "alamat_klien", lb: "Alamat Klien", span: 2, def: "Jl. Sudirman Kav. 52-53, Jakarta Selatan 12190" },
        ]},
        { title: "Daftar Tagihan", repeater: "items",
          colsDef: [
            { k: "deskripsi", lb: "Deskripsi Item / Jasa", w: "1fr" },
            { k: "qty", lb: "Qty", w: "58px", type: "number" },
            { k: "harga", lb: "Harga Satuan (Rp)", w: "126px", type: "number" },
          ],
          defRows: [
            { deskripsi: "Implementasi Server VPS & Reverse Proxy", qty: 1, harga: 4500000 },
            { deskripsi: "Setup CI/CD Pipeline & Monitoring", qty: 1, harga: 3250000 },
            { deskripsi: "Optimasi Database & Keamanan", qty: 2, harga: 1250000 },
          ]
        },
        { title: "Pajak, Diskon & Catatan", cols: 3, fields: [
          { k: "diskon_persen", lb: "Diskon (%)", type: "number", def: 0 },
          { k: "pajak_persen", lb: "PPN (%)", type: "number", def: 11 },
          { k: "kota", lb: "Kota Terbit", def: "Jakarta" },
          { k: "catatan", lb: "Catatan Pembayaran", type: "textarea", span: 3, def: "Mohon cantumkan nomor invoice pada berita transfer." },
        ]}
      ]
    },
    kuitansi_bisnis: {
      cat: "bisnis", code: "KWT", label: "Kuitansi Pembayaran Resmi",
      desc: "Bukti terima uang resmi perusahaan dengan terbilang otomatis.",
      sections: [
        { title: "Rincian Kuitansi", cols: 2, fields: [
          { k: "diterima_dari", lb: "Sudah Terima Dari", span: 2, req: true, def: "PT Nusantara Retail Indonesia" },
          { k: "jumlah", lb: "Jumlah Uang (Rp)", type: "number", req: true, def: 11377500 },
          { k: "metode", lb: "Metode Pembayaran", def: "Transfer Bank BCA" },
          { k: "untuk", lb: "Untuk Pembayaran", span: 2, def: "Pelunasan jasa implementasi infrastruktur cloud" },
          { k: "no_referensi", lb: "No. Referensi Transaksi", def: "TRX-20261201-8891" },
          { k: "kota", lb: "Kota Terbit", def: "Jakarta" },
        ]}
      ]
    },
    penawaran: {
      cat: "bisnis", code: "SPH", label: "Surat Penawaran Harga",
      desc: "Quotation resmi lengkap dengan syarat & ketentuan dan masa berlaku.",
      sections: [
        { title: "Tujuan Penawaran", cols: 2, fields: [
          { k: "kepada", lb: "Kepada Yth.", req: true, def: "PT Nusantara Retail Indonesia" },
          { k: "berlaku_hingga", lb: "Berlaku Hingga", type: "date", def: "2026-12-20" },
          { k: "alamat", lb: "Alamat Tujuan", span: 2, def: "Jl. Sudirman Kav. 52-53, Jakarta Selatan" },
          { k: "perihal", lb: "Kebutuhan / Perihal", span: 2, def: "pengembangan aplikasi web dan integrasi cloud" },
        ]},
        { title: "Rincian Penawaran", repeater: "items",
          colsDef: [
            { k: "deskripsi", lb: "Uraian Layanan / Produk", w: "1fr" },
            { k: "qty", lb: "Qty", w: "58px", type: "number" },
            { k: "harga", lb: "Harga Satuan (Rp)", w: "126px", type: "number" },
          ],
          defRows: [
            { deskripsi: "Analisis & Desain Arsitektur Sistem", qty: 1, harga: 5500000 },
            { deskripsi: "Pengembangan Frontend & Backend", qty: 1, harga: 15000000 },
          ]
        },
        { title: "Pajak & Syarat Ketentuan", cols: 2, fields: [
          { k: "pajak_persen", lb: "PPN (%)", type: "number", def: 11 },
          { k: "kota", lb: "Kota Terbit", def: "Jakarta" },
          { k: "syarat", lb: "Syarat & Ketentuan", type: "textarea", span: 2, def: "Pembayaran termin 50% DP dan 50% setelah serah terima.\nGaransi pemeliharaan 3 bulan setelah rilis." },
        ]}
      ]
    },
  };

  const GRADE_BOBOT = { "A": 4, "A-": 3.7, "B+": 3.3, "B": 3, "B-": 2.7, "C+": 2.3, "C": 2, "C-": 1.7, "D": 1, "E": 0 };

  // ---------- profil institusi (dimuat dari server) & seksi teks bebas ----------
  const PROFILES = {};

  async function loadProfiles() {
    try {
      const r = await fetch("/api/profiles");
      if (!r.ok) return;
      const j = await r.json();
      Object.assign(PROFILES, j.profiles || {});
    } catch {}
  }

  const PROSE_FIELDS = {
    skak: [
      { k: "judul", lb: "Judul Dokumen", span: 2, hint: "kosongkan untuk judul bawaan" },
      { k: "pembuka", lb: "Kalimat Pembuka", type: "textarea", span: 2 },
      { k: "isi", lb: "Paragraf Isi", type: "textarea", span: 2 },
      { k: "penutup", lb: "Kalimat Penutup", type: "textarea", span: 2 },
    ],
    transkrip: [
      { k: "judul", lb: "Judul Dokumen", span: 2 },
    ],
    kuitansi_akademik: [
      { k: "judul", lb: "Judul Dokumen", span: 2 },
    ],
    kuitansi_bisnis: [
      { k: "judul", lb: "Judul Dokumen", span: 2 },
    ],
    invoice: [
      { k: "judul", lb: "Judul Dokumen", span: 2 },
    ],
    sertifikat: [
      { k: "kalimat", lb: "Kalimat Ucapan / Isi Sertifikat", type: "textarea", span: 2 },
    ],
    penawaran: [
      { k: "judul", lb: "Judul Dokumen", span: 2 },
      { k: "pembuka", lb: "Paragraf Pembuka", type: "textarea", span: 2 },
      { k: "penutup", lb: "Paragraf Penutup", type: "textarea", span: 2 },
    ],
  };

  function kopSection(cat) {
    const pr = PROFILES[cat] || {};
    return {
      title: "Kop Surat & Penandatangan",
      cols: 2,
      fields: [
        { k: "inst_name", lb: "Nama Institusi (kop)", span: 2, def: pr.name || "" },
        { k: "inst_unit", lb: "Unit / Fakultas (kop)", span: 2, def: pr.unit || "" },
        { k: "inst_address", lb: "Alamat (kop)", span: 2, def: pr.address || "" },
        { k: "inst_contact", lb: "Kontak · Email · Web (kop)", span: 2, def: pr.contact || "" },
        { k: "signer_name", lb: "Nama Penandatangan", def: pr.signer_name || "" },
        { k: "signer_title", lb: "Jabatan", def: pr.signer_title || "" },
        { k: "signer_id", lb: "NIP / ID Penandatangan", span: 2, def: pr.signer_id || "" },
      ],
    };
  }

  function allSections(docType) {
    const sc = SCHEMAS[docType];
    const out = sc.sections.slice();
    const prose = PROSE_FIELDS[docType];
    if (prose) out.push({ title: "Teks & Judul (opsional)", cols: 2, fields: prose, collapsed: true });
    out.push({ ...kopSection(sc.cat), collapsed: true });
    return out;
  }

  const state = {
    docType: "skak",
    data: {},
    pvTimer: null,
  };

  // =========================================================================
  // UTIL
  // =========================================================================
  function toast(msg, isErr) {
    const t = $("toast");
    t.textContent = msg;
    t.className = "toast show" + (isErr ? " err" : "");
    clearTimeout(t._h);
    t._h = setTimeout(() => { t.className = "toast"; }, 3400);
  }
  function esc(s) {
    return String(s ?? "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
  }
  function fmtRp(n) {
    return "Rp " + Math.round(Number(n || 0)).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  }

  async function api(url, opts = {}) {
    const res = await fetch(url, opts);
    if (res.status === 401) {
      showGate();
      throw new Error("Sesi berakhir, silakan login ulang.");
    }
    return res;
  }

  // =========================================================================
  // AUTH GATE
  // =========================================================================
  function showGate() {
    $("gate").classList.remove("hidden");
    $("app").classList.add("hidden");
  }
  function showApp() {
    $("gate").classList.add("hidden");
    $("app").classList.remove("hidden");
  }

  async function checkSession() {
    try {
      const r = await fetch("/api/admin/me");
      if (r.ok) {
        showApp();
        await initStudio();
      } else {
        showGate();
      }
    } catch {
      showGate();
    }
  }

  $("gate-btn").addEventListener("click", async () => {
    const tok = $("gate-token").value.trim();
    if (!tok) { $("gate-err").textContent = "Token wajib diisi."; return; }
    $("gate-btn").disabled = true;
    $("gate-err").textContent = "";
    try {
      const r = await fetch("/api/admin/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token: tok }),
      });
      if (!r.ok) {
        const d = await r.json().catch(() => ({}));
        throw new Error(d.detail || "Token salah.");
      }
      showApp();
      await initStudio();
    } catch (e) {
      $("gate-err").textContent = e.message;
    } finally {
      $("gate-btn").disabled = false;
    }
  });
  $("gate-token").addEventListener("keydown", (e) => { if (e.key === "Enter") $("gate-btn").click(); });

  $("btn-logout").addEventListener("click", async () => {
    await fetch("/api/admin/logout", { method: "POST" });
    showGate();
  });

  // =========================================================================
  // SIDEBAR + FORM BUILDER
  // =========================================================================
  function buildSidebar() {
    const groups = [
      { key: "akademik", label: "Dokumen Akademik" },
      { key: "sertifikat", label: "Sertifikat & ID Card" },
      { key: "bisnis", label: "Dokumen Bisnis" },
    ];
    let html = "";
    groups.forEach((g) => {
      html += `<div class="grp"><div class="grp-t">${g.label}</div>`;
      Object.entries(SCHEMAS).forEach(([k, sc]) => {
        if (sc.cat !== g.key) return;
        const active = k === state.docType ? " active" : "";
        html += `<button type="button" class="nav${active}" data-type="${k}">${esc(sc.label)}<span class="k">${sc.code}</span></button>`;
      });
      html += `</div>`;
    });
    $("side").innerHTML = html;
    $("side").querySelectorAll("button.nav").forEach((b) => {
      b.addEventListener("click", () => selectType(b.dataset.type));
    });

    // isi opsi bulk modal juga
    $("bulk-type").innerHTML = Object.entries(SCHEMAS)
      .map(([k, sc]) => `<option value="${k}">${esc(sc.label)} (${sc.code})</option>`).join("");
  }

  function defaultsFor(docType) {
    const out = {};
    allSections(docType).forEach((sec) => {
      if (sec.fields) sec.fields.forEach((f) => { if (f.def !== undefined) out[f.k] = f.def; });
      if (sec.repeater) out[sec.repeater] = JSON.parse(JSON.stringify(sec.defRows));
    });
    return out;
  }

  function selectType(docType, presetData = null) {
    if (!SCHEMAS[docType]) return;
    state.docType = docType;
    state.data = presetData ? JSON.parse(JSON.stringify(presetData)) : defaultsFor(docType);
    $("result-slot").innerHTML = "";
    buildSidebar();
    renderForm();
    schedulePreview(50);
  }

  function renderForm() {
    const sc = SCHEMAS[state.docType];
    $("ftitle").textContent = sc.label;
    $("fdesc").textContent = sc.desc;

    let html = "";
    allSections(state.docType).forEach((sec, si) => {
      html += sec.collapsed
        ? `<details class="sect"><summary style="cursor:pointer;font-size:11.5px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--faint);margin-bottom:4px">${esc(sec.title)}</summary><div style="margin-top:12px">`
        : `<div class="sect"><h3>${esc(sec.title)}</h3>`;
      if (sec.fields) {
        const cls = sec.cols === 3 ? "grid3" : sec.cols === 2 ? "grid2" : "";
        html += `<div class="${cls}">`;
        sec.fields.forEach((f) => {
          const val = state.data[f.k] ?? "";
          const span = f.span ? ` style="grid-column:span ${f.span}"` : "";
          if (f.type === "textarea") {
            html += `<label class="f"${span}><span class="lb">${esc(f.lb)}</span>
              <textarea data-k="${f.k}">${esc(val)}</textarea></label>`;
          } else if (f.type === "photo") {
            const has = Boolean(val);
            html += `<label class="f"${span}><span class="lb">${esc(f.lb)}</span>
              <input type="file" accept="image/*" data-photo="${f.k}">
              <div class="hint">${has ? "Foto terpasang (unggah lagi untuk ganti)" : "Opsional · PNG/JPG maks 5MB"}</div></label>`;
          } else {
            const t = f.type || "text";
            const hintHtml = f.hint ? `<div class="hint" style="font-size:11px;color:#64748B;margin-top:3px">${esc(f.hint)}</div>` : "";
            html += `<label class="f"${span}><span class="lb">${esc(f.lb)}${f.req ? " *" : ""}</span>
              <input type="${t}" data-k="${f.k}" value="${esc(val)}">${hintHtml}</label>`;
          }
        });
        html += `</div>`;
      }
      if (sec.repeater) {
        html += `<div data-rep="${sec.repeater}"></div>`;
      }
      html += sec.collapsed ? `</div></details>` : `</div>`;
    });

    $("form").innerHTML = html;

    // bind inputs
    $("form").querySelectorAll("[data-k]").forEach((el) => {
      el.addEventListener("input", () => {
        const k = el.dataset.k;
        state.data[k] = el.type === "number" ? (el.value === "" ? "" : Number(el.value)) : el.value;
        schedulePreview();
      });
    });

    // bind photo upload
    $("form").querySelectorAll("[data-photo]").forEach((el) => {
      el.addEventListener("change", async () => {
        const f = el.files[0];
        if (!f) return;
        const fd = new FormData();
        fd.append("file", f);
        try {
          const r = await api("/api/upload/photo", { method: "POST", body: fd });
          const j = await r.json();
          if (!r.ok) throw new Error(j.detail || "Gagal unggah foto");
          state.data[el.dataset.photo] = j.data_uri;
          toast("Foto terpasang.");
          schedulePreview(50);
        } catch (e) { toast(e.message, true); }
      });
    });

    // render repeaters
    allSections(state.docType).forEach((sec) => { if (sec.repeater) renderRepeater(sec); });
  }

  function renderRepeater(sec) {
    const key = sec.repeater;
    const host = $("form").querySelector(`[data-rep="${key}"]`);
    if (!host) return;
    const rows = state.data[key] || [];
    const widths = sec.colsDef.map((c) => c.w).join(" ") + " 34px";

    let summary = "";
    if (key === "mata_kuliah") {
      let sks = 0, mutu = 0;
      rows.forEach((r) => { const s = Number(r.sks||0), b = Number(r.bobot||0); sks += s; mutu += s * b; });
      const ipk = sks ? (mutu / sks).toFixed(2) : "0.00";
      summary = `Total SKS: <b>${sks}</b> &nbsp;·&nbsp; IPK: <b>${ipk}</b>`;
    } else {
      let sub = 0;
      rows.forEach((r) => { sub += Number(r.qty||0) * Number(r.harga||0); });
      summary = `Subtotal: <b>${fmtRp(sub)}</b>`;
    }

    let html = `<div class="rep">
      <div class="rep-head" style="grid-template-columns:${widths}">
        ${sec.colsDef.map((c) => `<div>${esc(c.lb)}</div>`).join("")}<div></div>
      </div>`;

    rows.forEach((row, idx) => {
      html += `<div class="rep-row" style="grid-template-columns:${widths}">`;
      sec.colsDef.forEach((c) => {
        const t = c.type || "text";
        html += `<div><input type="${t}" step="any" data-ri="${idx}" data-rk="${c.k}" value="${esc(row[c.k] ?? "")}"></div>`;
      });
      html += `<div style="text-align:center"><button type="button" class="del" data-del="${idx}" title="Hapus">&times;</button></div>`;
      html += `</div>`;
    });

    html += `<div class="rep-foot">
      <button type="button" class="btn-ghost btn-sm" data-add="${key}">+ Tambah Baris</button>
      <div class="rep-total">${summary}</div>
    </div></div>`;

    host.innerHTML = html;

    host.querySelectorAll("input[data-ri]").forEach((inp) => {
      inp.addEventListener("input", () => {
        const i = Number(inp.dataset.ri), k = inp.dataset.rk;
        const val = inp.type === "number" ? Number(inp.value || 0) : inp.value;
        state.data[key][i][k] = val;
        if (key === "mata_kuliah" && k === "nilai") {
          const g = String(val).trim().toUpperCase();
          if (g in GRADE_BOBOT) {
            state.data[key][i].bobot = GRADE_BOBOT[g];
            const bInp = host.querySelector(`input[data-ri="${i}"][data-rk="bobot"]`);
            if (bInp) bInp.value = GRADE_BOBOT[g];
          }
        }
        // update summary only
        const totEl = host.querySelector(".rep-total");
        if (totEl) {
          if (key === "mata_kuliah") {
            let sks = 0, mutu = 0;
            state.data[key].forEach((r) => { const s=Number(r.sks||0), b=Number(r.bobot||0); sks+=s; mutu+=s*b; });
            totEl.innerHTML = `Total SKS: <b>${sks}</b> &nbsp;·&nbsp; IPK: <b>${sks?(mutu/sks).toFixed(2):"0.00"}</b>`;
          } else {
            let sub = 0;
            state.data[key].forEach((r) => { sub += Number(r.qty||0) * Number(r.harga||0); });
            totEl.innerHTML = `Subtotal: <b>${fmtRp(sub)}</b>`;
          }
        }
        schedulePreview();
      });
    });

    host.querySelectorAll("button[data-del]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.data[key].splice(Number(btn.dataset.del), 1);
        renderRepeater(sec);
        schedulePreview(50);
      });
    });

    const addBtn = host.querySelector(`button[data-add="${key}"]`);
    if (addBtn) {
      addBtn.addEventListener("click", () => {
        const blank = {};
        sec.colsDef.forEach((c) => { blank[c.k] = c.type === "number" ? 0 : ""; });
        if (key === "items") blank.qty = 1;
        state.data[key].push(blank);
        renderRepeater(sec);
      });
    }
  }

  // =========================================================================
  // PREVIEW + GENERATE PDF
  // =========================================================================

  // ---- edit langsung pada dokumen di dalam pratinjau ----
  function bindInlineEditing(doc) {
    doc.querySelectorAll("[data-bind]").forEach((el) => {
      el.style.cursor = "text";
      el.title = "Klik untuk mengedit teks ini";
      el.addEventListener("mouseenter", () => {
        if (el.isContentEditable) return;
        el.style.boxShadow = "0 0 0 2px rgba(37,99,235,.45)";
      });
      el.addEventListener("mouseleave", () => {
        if (el.isContentEditable) return;
        el.style.boxShadow = "";
      });
      el.addEventListener("click", (ev) => {
        ev.stopPropagation();
        el.contentEditable = "true";
        el.style.boxShadow = "0 0 0 2px #2563EB";
        el.style.background = "rgba(37,99,235,.07)";
        el.focus();
      });
      const commit = () => {
        if (!el.isContentEditable) return;
        const key = el.dataset.bind;
        const val = (el.innerText || "").replace(/\u00a0/g, " ").trim();
        el.contentEditable = "false";
        el.style.boxShadow = "";
        el.style.background = "";
        state.data[key] = val;
        const inp = document.querySelector(`#form [data-k="${key}"]`);
        if (inp) { inp.value = val; }
        schedulePreview(80);
        toast("Teks diperbarui: " + val.slice(0, 32));
      };
      el.addEventListener("blur", commit);
      el.addEventListener("keydown", (ev) => {
        if (ev.key === "Escape") { ev.preventDefault(); el.blur(); }
        if (ev.key === "Enter" && !ev.shiftKey && el.tagName !== "P" && el.tagName !== "DIV") {
          ev.preventDefault();
          el.blur();
        }
      });
    });
  }

  function schedulePreview(delay = 420) {
    clearTimeout(state.pvTimer);
    state.pvTimer = setTimeout(runPreview, delay);
  }

  async function runPreview() {
    $("pv-state").textContent = "Merender pratinjau…";
    try {
      const r = await api("/api/preview", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ doc_type: state.docType, data: state.data }),
      });
      const j = await r.json();
      if (!r.ok) throw new Error(j.detail || "Gagal pratinjau");
      const frame = $("pv");
      frame.onload = () => {
        try {
          const doc = frame.contentDocument;
          if (!doc || !doc.body) return;
          const docW = doc.body.scrollWidth;
          const paneW = frame.clientWidth - 8;
          if (docW > paneW && paneW > 120) {
            doc.body.style.zoom = (paneW / docW).toFixed(3);
          }
          frame.style.height = Math.max(460, doc.documentElement.scrollHeight + 20) + "px";
          bindInlineEditing(doc);
        } catch {}
      };
      frame.srcdoc = j.html;
      $("pv-state").textContent = "Pratinjau langsung";
    } catch (e) {
      $("pv-state").textContent = "Pratinjau gagal: " + e.message;
    }
  }

  
  // ---- mobile switcher Editor / Pratinjau ----
  function setMobView(view) {
    const lay = $("layout");
    if (!lay) return;
    lay.classList.toggle("show-pv", view === "pv");
    document.querySelectorAll("#mob-tabs button").forEach((b) => {
      b.classList.toggle("active", b.dataset.mob === view);
    });
    if (view === "pv") runPreview();
  }
  document.querySelectorAll("#mob-tabs button").forEach((b) => {
    b.addEventListener("click", () => setMobView(b.dataset.mob));
  });

  $("btn-preview").addEventListener("click", () => {
    if (window.innerWidth <= 1100) setMobView("pv"); else runPreview();
  });

  $("btn-generate").addEventListener("click", async () => {
    const btn = $("btn-generate");
    btn.disabled = true;
    btn.textContent = "Membuat PDF…";
    try {
      const r = await api("/api/documents", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ doc_type: state.docType, data: state.data }),
      });
      const j = await r.json();
      if (!r.ok) throw new Error(j.detail || "Gagal membuat dokumen.");
      const d = j.document;
      $("pv-serial").textContent = d.serial_number;
      $("result-slot").innerHTML = `
        <div class="result">
          <h4>Dokumen resmi diterbitkan</h4>
          <div class="serial">${esc(d.serial_number)}</div>
          <div class="muted" style="font-size:12px">Penerima: ${esc(d.recipient_name)}</div>
          <div class="acts">
            <a class="btn-primary btn-sm" style="padding:7px 13px;border-radius:7px;color:#fff;text-decoration:none"
               href="${esc(d.download_url)}" target="_blank">Unduh PDF</a>
            <a class="btn-ghost btn-sm" style="padding:7px 13px;border-radius:7px;border:1px solid var(--border-strong);color:var(--text);text-decoration:none"
               href="${esc(d.verify_url)}" target="_blank">Cek Verifikasi QR</a>
          </div>
        </div>`;
      toast("Dokumen diterbitkan: " + d.serial_number);
      $("result-slot").scrollIntoView({ behavior: "smooth", block: "nearest" });
    } catch (e) {
      toast(e.message, true);
    } finally {
      btn.disabled = false;
      btn.textContent = "Generate PDF";
    }
  });

  // =========================================================================
  // BULK CSV MODAL
  // =========================================================================
  $("btn-bulk").addEventListener("click", () => {
    $("bulk-type").value = state.docType;
    $("bulk-modal").classList.add("show");
  });
  $("bulk-cancel").addEventListener("click", () => $("bulk-modal").classList.remove("show"));
  $("bulk-modal").addEventListener("click", (e) => {
    if (e.target === $("bulk-modal")) $("bulk-modal").classList.remove("show");
  });

  $("bulk-run").addEventListener("click", async () => {
    const btn = $("bulk-run");
    const fd = new FormData();
    fd.append("doc_type", $("bulk-type").value);
    const f = $("bulk-file").files[0];
    if (f) fd.append("file", f);
    fd.append("csv_text", $("bulk-text").value);
    btn.disabled = true;
    btn.textContent = "Memproses ZIP…";
    try {
      const r = await api("/api/bulk", { method: "POST", body: fd });
      if (!r.ok) {
        const j = await r.json().catch(() => ({}));
        throw new Error(j.detail || "Gagal generate massal");
      }
      const count = r.headers.get("X-Generated-Count") || "?";
      const blob = await r.blob();
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `batch-${$("bulk-type").value}.zip`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 4000);
      $("bulk-modal").classList.remove("show");
      toast(`Berhasil membuat ${count} PDF dalam arsip ZIP.`);
    } catch (e) {
      toast(e.message, true);
    } finally {
      btn.disabled = false;
      btn.textContent = "Generate ZIP";
    }
  });

  // =========================================================================
  // INIT
  // =========================================================================
  async function initStudio() {
    await loadProfiles();
    const params = new URLSearchParams(location.search);
    const loadId = params.get("load");
    const typeParam = params.get("type");

    if (loadId) {
      try {
        const r = await api(`/api/documents/${encodeURIComponent(loadId)}`);
        if (r.ok) {
          const j = await r.json();
          const doc = j.document;
          selectType(doc.doc_type, doc.payload);
          toast(`Dimuat dari arsip: ${doc.serial_number}`);
          return;
        }
      } catch {}
    }
    selectType(typeParam && SCHEMAS[typeParam] ? typeParam : "skak");
  }

  checkSession();
})();