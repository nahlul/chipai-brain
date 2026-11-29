/**
 * Gampong Blower (Sukaramai) — Vanilla JS Interactions
 * Fitur:
 *   1. Lini masa sejarah interaktif
 *   2. Pencarian dan filter kategori layanan administrasi
 *   3. Animated demographic counter
 *   4. Sticky navbar, scrollspy, dan drawer mobile
 *   5. Modal detail kegiatan gampong
 */

(function () {
  "use strict";

  /* ==========================================================================
     1. DATA HISTORIS (TAB ERA SEJARAH)
     ========================================================================== */
  const SEJARAH_DATA = {
    kolonial: {
      range: "1873 – 1942",
      title: "Tangsi Militer dan Nama yang Melekat dari Tuan Tanah",
      paras: [
        "Kawasan yang hari ini dikenal sebagai Gampong Sukaramai tumbuh di lingkar luar inti kota Kutaraja pada masa Hindia Belanda. Kedudukannya yang berdekatan dengan pusat militer dan administrasi kolonial menjadikannya kawasan strategis.",
        "Di sinilah dibangun kompleks pemakaman militer Belanda Kerkhof Peucut, tempat ribuan serdadu dan jenderal Belanda—termasuk Mayor Jenderal J.H.R. Köhler yang tewas di depan Masjid Raya Baiturrahman pada April 1873—dimakamkan. Keberadaan kompleks ini mencerminkan sengitnya Perang Aceh yang berlangsung selama puluhan tahun.",
        "Nama 'Blower' sendiri berakar dari nama seorang tuan tanah berkebangsaan Belanda bernama Balchover (kerap dieja Bolchover). Ia membeli sebidang lahan luas untuk perumahan dan perkebunan kelapa. Karena pelafalan 'Balchover' sulit diucapkan oleh lidah masyarakat Aceh, nama itu disederhanakan menjadi 'Blower' dan terus diwariskan lintas generasi.",
      ],
      facts: [
        { label: "Kutaraja", desc: "Pusat kedudukan militer dan pemerintahan Hindia Belanda di Aceh." },
        { label: "Kerkhof Peucut", desc: "Makam militer Belanda dengan sekitar 2.200 nisan prajurit dan perwira." },
        { label: "Balchover → Blower", desc: "Perubahan fonetis nama pemilik lahan kelapa menjadi sebutan gampong." },
      ],
    },
    kemerdekaan: {
      range: "1945 – 2004",
      title: "Penetapan Nama Sukaramai dan Transformasi Menjadi Permukiman Warga",
      paras: [
        "Pasca-proklamasi kemerdekaan Republik Indonesia, struktur tata kelola wilayah di Banda Aceh mengalami penyesuaian administratif. Kawasan ini secara resmi dinamai Gampong Sukaramai, menggambarkan harapan akan sebuah lingkungan permukiman yang damai, tenteram, dan ramai oleh kehidupan masyarakat sipil.",
        "Meskipun nama Sukaramai tercatat dalam seluruh dokumen kependudukan resmi dan administrasi pemerintahan, masyarakat Banda Aceh tetap akrab menyebut kawasan ini sebagai 'Blower'. Dua nama ini hidup berdampingan secara harmonis: Sukaramai sebagai identitas formal kenegaraan, dan Blower sebagai pengikat memori kolektif warga kota.",
        "Pada kurun waktu ini, Sukaramai berkembang pesat menjadi kawasan hunian padat yang dihuni beragam latar belakang warga, didukung letaknya yang sangat dekat dengan fasilitas pendidikan dan pusat kota.",
      ],
      facts: [
        { label: "Nama Resmi", desc: "Gampong Sukaramai ditetapkan di bawah Kemukiman Putro Phang." },
        { label: "Dualisme Nama", desc: "Sukaramai untuk administrasi resmi, Blower untuk pergaulan sehari-hari." },
        { label: "Karakter Wilayah", desc: "Beralih penuh dari zona tangsi militer menjadi permukiman warga sipil." },
      ],
    },
    tsunami: {
      range: "2004 – 2010",
      title: "Keteguhan Warga Menghadapi Bencana dan Masa Rekonstruksi",
      paras: [
        "Gempa bumi berkekuatan dahsyat dan gelombang tsunami yang melanda pesisir Aceh pada 26 Desember 2004 turut memberikan dampak signifikan bagi Gampong Sukaramai. Meski berjarak beberapa kilometer dari garis pantai, gelombang air pasang menerobos ke sejumlah titik rendah di Baiturrahman, merusak rumah warga dan fasilitas lingkungan.",
        "Dalam fase darurat, Meunasah gampong dan titik-titik yang lebih tinggi menjadi posko penyelamatan warga. Solidaritas antarsesama warga serta bantuan relawan kemanusiaan menjadi modal utama bertahan pada hari-hari pertama pascabencana.",
        "Fase rehabilitasi dan rekonstruksi bersama Badan Rehabilitasi dan Rekonstruksi (BRR) Aceh-Nias serta berbagai lembaga donor berhasil membangun kembali hunian warga, memperbaiki saluran drainase, serta menata ulang fasilitas sanitasi dan jalan lingkungan gampong.",
      ],
      facts: [
        { label: "Solidaritas Meunasah", desc: "Meunasah gampong berfungsi sebagai pusat bantuan dan koordinasi warga." },
        { label: "Fase Rekonstruksi", desc: "Pembangunan kembali hunian warga bersama BRR Aceh-Nias dan donor." },
        { label: "Ketahanan Warga", desc: "Pemulihan modal sosial dan perekonomian gampong dalam kurun 5 tahun." },
      ],
    },
    kini: {
      range: "2010 – Sekarang",
      title: "Kawasan Hunian Strategis, Pusat Pendidikan, dan Geliat Kuliner",
      paras: [
        "Memasuki era modern, Gampong Sukaramai (Blower) menjelma sebagai salah satu gampong paling dinamis di Kecamatan Baiturrahman. Posisi geografisnya yang hanya hitungan menit dari Masjid Raya Baiturrahman dan Lapangan Blang Padang menjadikannya magnet hunian bagi aparatur sipil, pelajar, hingga pekerja swasta.",
        "Gampong ini juga dikenal sebagai salah satu sentra kuliner khas Aceh. Warung kopi legendaris, mi Aceh, dan beragam jajanan tradisional tumbuh di sepanjang jalan penghubung, menghidupkan denyut ekonomi mikro warga gampong dari pagi hingga malam hari.",
        "Pemerintah Gampong Sukaramai terus berbenah menghadirkan pelayanan administrasi yang transparan, pengelolaan sampah terpadu, serta pemanfaatan teknologi informasi untuk mempererat komunikasi antara keuchik dan warga.",
      ],
      facts: [
        { label: "Pusat Kuliner", desc: "Deretan kedai kopi dan warung mi Aceh yang ramai dikunjungi warga kota." },
        { label: "Akses Utama", desc: "Terhubung langsung dengan koridor Teuku Umar dan pusat kota Banda Aceh." },
        { label: "Layanan Digital", desc: "Penyediaan informasi publik dan administrasi warga yang semakin terbuka." },
      ],
    },
  };

  function initTimeline() {
    const tabs = document.querySelectorAll(".era-tab");
    const railItems = document.querySelectorAll(".rail-steps li");
    const panel = document.getElementById("eraPanel");
    if (!panel) return;

    function renderEra(key) {
      const data = SEJARAH_DATA[key];
      if (!data) return;

      // Efek transisi halus
      panel.classList.add("is-fading");
      setTimeout(() => {
        const parasHtml = data.paras.map((p) => `<p>${p}</p>`).join("");
        const factsHtml = data.facts
          .map((f) => `<li><strong>${f.label}:</strong> ${f.desc}</li>`)
          .join("");

        panel.innerHTML = `
          <p class="era-range">${data.range}</p>
          <h3>${data.title}</h3>
          ${parasHtml}
          <ul class="fact-list">${factsHtml}</ul>
        `;
        panel.classList.remove("is-fading");
      }, 160);

      // Sinkronisasi status tombol tab
      tabs.forEach((t) => {
        const isActive = t.dataset.era === key;
        t.classList.toggle("is-active", isActive);
        t.setAttribute("aria-selected", isActive ? "true" : "false");
      });

      // Sinkronisasi status rail sebelah kiri
      railItems.forEach((r) => {
        r.classList.toggle("is-active", r.dataset.era === key);
      });
    }

    tabs.forEach((t) => {
      t.addEventListener("click", () => renderEra(t.dataset.era));
    });

    railItems.forEach((r) => {
      r.addEventListener("click", () => renderEra(r.dataset.era));
    });
  }

  /* ==========================================================================
     2. DATA & FITUR LAYANAN PERSYARATAN SURAT
     ========================================================================== */
  const LAYANAN_DATA = [
    {
      id: "domisili",
      kategori: "kependudukan",
      judul: "Surat Keterangan Domisili",
      deskripsi:
        "Surat resmi yang menerangkan bahwa pemohon berdomisili sah di wilayah Gampong Sukaramai.",
      syarat: [
        "Fotokopi KTP pemohon",
        "Fotokopi Kartu Keluarga (KK)",
        "Surat pengantar dari Ulee Jurong (Kepala Dusun) setempat",
        "Pasfoto 3x4 (1 lembar, latar merah/biru)",
      ],
      waktu: "1 hari kerja",
    },
    {
      id: "usaha",
      kategori: "usaha",
      judul: "Surat Keterangan Usaha (SKU)",
      deskripsi:
        "Dibutuhkan untuk pengajuan izin usaha, pembukaan rekening bank usaha, atau pengajuan KUR perbankan.",
      syarat: [
        "Fotokopi KTP & KK pemilik usaha",
        "Pengantar dari Ulee Jurong wilayah tempat usaha berada",
        "Foto tempat atau kegiatan usaha (tampak depan)",
        "Bukti lunas retribusi gampong bila berlaku",
      ],
      waktu: "1 – 2 hari kerja",
    },
    {
      id: "ktp-kk",
      kategori: "kependudukan",
      judul: "Pengantar KTP & Kartu Keluarga Baru",
      deskripsi:
        "Pengantar dari keuchik untuk perekaman e-KTP, pembaharuan KK, atau penambahan anggota keluarga ke Disdukcapil.",
      syarat: [
        "Kartu Keluarga asli lama",
        "Surat pengantar dari Ulee Jurong",
        "Fotokopi buku nikah / akta perkawinan (bagi keluarga baru)",
        "Fotokopi akta kelahiran anggota keluarga baru",
      ],
      waktu: "1 hari kerja",
    },
    {
      id: "kelahiran",
      kategori: "kependudukan",
      judul: "Surat Keterangan Kelahiran",
      deskripsi:
        "Dasar pengurusan Akta Kelahiran anak di Dinas Kependudukan dan Pencatatan Sipil Kota Banda Aceh.",
      syarat: [
        "Surat keterangan lahir dari bidan, dokter, atau rumah sakit",
        "Fotokopi KTP kedua orang tua",
        "Fotokopi Kartu Keluarga & Buku Nikah orang tua",
        "KTP 2 orang saksi kelahiran",
      ],
      waktu: "1 hari kerja",
    },
    {
      id: "kematian",
      kategori: "umum",
      judul: "Surat Keterangan Kematian",
      deskripsi:
        "Pencatatan resmi warga yang meninggal dunia untuk penerbitan Akta Kematian dan penutupan data kependudukan.",
      syarat: [
        "Surat kematian dari rumah sakit atau pernyataan saksi",
        "KTP dan Kartu Keluarga almarhum/almarhumah",
        "KTP pelapor (anggota keluarga / ahli waris)",
        "Pengantar dari Ulee Jurong setempat",
      ],
      waktu: "Hari yang sama (prioritas)",
    },
    {
      id: "tidak-mampu",
      kategori: "umum",
      judul: "Surat Keterangan Tidak Mampu (SKTM)",
      deskripsi:
        "Diperuntukkan bagi warga berpenghasilan rendah untuk pengajuan beasiswa, jaminan kesehatan, atau keringanan biaya.",
      syarat: [
        "Fotokopi KTP dan Kartu Keluarga",
        "Pengantar dari Ulee Jurong yang memvalidasi kondisi ekonomi",
        "Surat pernyataan tidak mampu bermaterai cukup",
        "Foto kondisi rumah (tampak depan dan dalam)",
      ],
      waktu: "1 – 2 hari kerja",
    },
  ];

  function initLayanan() {
    const listEl = document.getElementById("layananList");
    const searchInput = document.getElementById("layananSearch");
    const chips = document.querySelectorAll(".chip");
    const emptyEl = document.getElementById("emptyState");
    const countEl = document.getElementById("resultCount");
    if (!listEl || !searchInput) return;

    let activeFilter = "semua";
    let searchQuery = "";

    function render() {
      const q = searchQuery.trim().toLowerCase();
      const filtered = LAYANAN_DATA.filter((item) => {
        const matchesCategory =
          activeFilter === "semua" || item.kategori === activeFilter;
        const matchesText =
          !q ||
          item.judul.toLowerCase().includes(q) ||
          item.deskripsi.toLowerCase().includes(q) ||
          item.syarat.some((s) => s.toLowerCase().includes(q));
        return matchesCategory && matchesText;
      });

      if (filtered.length === 0) {
        listEl.innerHTML = "";
        emptyEl.hidden = false;
        countEl.textContent = "0 layanan ditemukan";
        return;
      }

      emptyEl.hidden = true;
      countEl.textContent = `Menampilkan ${filtered.length} dari ${LAYANAN_DATA.length} layanan`;

      listEl.innerHTML = filtered
        .map(
          (item) => `
        <article class="layanan-card" data-category="${item.kategori}">
          <div class="layanan-head">
            <h3>${item.judul}</h3>
            <span class="layanan-cat">${item.kategori}</span>
          </div>
          <p class="layanan-desc">${item.deskripsi}</p>
          <ul class="layanan-req">
            ${item.syarat.map((s) => `<li>${s}</li>`).join("")}
          </ul>
          <p class="layanan-meta">Estimasi proses: <strong>${item.waktu}</strong> &middot; Gratis / Tanpa Biaya</p>
        </article>
      `
        )
        .join("");
    }

    searchInput.addEventListener("input", (e) => {
      searchQuery = e.target.value;
      render();
    });

    chips.forEach((chip) => {
      chip.addEventListener("click", () => {
        chips.forEach((c) => c.classList.remove("is-active"));
        chip.classList.add("is-active");
        activeFilter = chip.dataset.filter;
        render();
      });
    });

    render();
  }

  /* ==========================================================================
     3. ANIMATED COUNTER DEMOGRAFI (INTERSECTION OBSERVER)
     ========================================================================== */
  function initCounters() {
    const statEls = document.querySelectorAll(".stat-number");
    if (statEls.length === 0) return;

    const observer = new IntersectionObserver(
      (entries, obs) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            animateCounter(entry.target);
            obs.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.4 }
    );

    statEls.forEach((el) => observer.observe(el));

    function animateCounter(el) {
      const target = parseFloat(el.dataset.count);
      const decimals = parseInt(el.dataset.decimals || "0", 10);
      const duration = 1400; // milidetik
      const startTime = performance.now();

      function update(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);
        // Easing: easeOutCubic
        const ease = 1 - Math.pow(1 - progress, 3);
        const current = target * ease;

        if (decimals > 0) {
          el.textContent = current.toLocaleString("id-ID", {
            minimumFractionDigits: decimals,
            maximumFractionDigits: decimals,
          });
        } else {
          el.textContent = Math.round(current).toLocaleString("id-ID");
        }

        if (progress < 1) {
          requestAnimationFrame(update);
        } else {
          if (decimals > 0) {
            el.textContent = target.toLocaleString("id-ID", {
              minimumFractionDigits: decimals,
              maximumFractionDigits: decimals,
            });
          } else {
            el.textContent = target.toLocaleString("id-ID");
          }
        }
      }

      requestAnimationFrame(update);
    }
  }

  /* ==========================================================================
     4. NAVBAR STICKY, ACTIVE SCROLLSPY, DAN DRAWER MOBILE
     ========================================================================== */
  function initNav() {
    const nav = document.getElementById("siteNav");
    const toggle = document.getElementById("navToggle");
    const drawer = document.getElementById("drawer");
    const scrim = document.getElementById("drawerScrim");
    const navLinks = document.querySelectorAll(".nav-links .nav-link");
    const drawerLinks = document.querySelectorAll(".drawer-links a");
    const sections = document.querySelectorAll("main section[id]");

    // Efek shadow saat discroll
    window.addEventListener("scroll", () => {
      if (nav) {
        nav.classList.toggle("is-scrolled", window.scrollY > 20);
      }
    });

    // Toggle drawer mobile
    function openDrawer() {
      drawer.classList.add("is-open");
      drawer.setAttribute("aria-hidden", "false");
      toggle.setAttribute("aria-expanded", "true");
      scrim.hidden = false;
      document.body.style.overflow = "hidden";
    }

    function closeDrawer() {
      drawer.classList.remove("is-open");
      drawer.setAttribute("aria-hidden", "true");
      toggle.setAttribute("aria-expanded", "false");
      scrim.hidden = true;
      document.body.style.overflow = "";
    }

    if (toggle && drawer && scrim) {
      toggle.addEventListener("click", () => {
        const isOpen = drawer.classList.contains("is-open");
        isOpen ? closeDrawer() : openDrawer();
      });
      scrim.addEventListener("click", closeDrawer);
      drawerLinks.forEach((a) => a.addEventListener("click", closeDrawer));
    }

    // ScrollSpy dengan IntersectionObserver
    const spyObserver = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            const id = entry.target.getAttribute("id");
            navLinks.forEach((link) => {
              const href = link.getAttribute("href");
              const isMatch = href === `#${id}`;
              link.classList.toggle("is-active", isMatch);
            });
          }
        });
      },
      {
        rootMargin: "-25% 0px -65% 0px",
      }
    );

    sections.forEach((s) => spyObserver.observe(s));
  }

  /* ==========================================================================
     5. MODAL DETAIL KEGIATAN GAMPONG
     ========================================================================== */
  const KEGIATAN_DATA = [
    {
      id: "kenduri-blang",
      tag: "Tradisi & Kebudayaan",
      judul: "Khanduri Blang & Doa Syukur Gampong",
      ringkasan:
        "Tradisi turun-temurun warga Aceh sebagai wujud rasa syukur atas hasil rezeki dan doa bersama demi keselamatan lingkungan gampong.",
      detail:
        "Meskipun Sukaramai telah berkembang menjadi kawasan perkotaan yang padat, tradisi Khanduri tetap dipelihara warga sebagai perekat persaudaraan. Acara diawali dengan zikir dan doa bersama di Meunasah gampong yang dipimpin oleh Imum Meunasah, dilanjutkan dengan makan bersama hidangan kuah beulangong khas Aceh yang dimasak secara bergotong royong oleh para pemuda gampong.",
      fakta: [
        { label: "Waktu", val: "Awal musim panen / agenda tahunan" },
        { label: "Lokasi", val: "Halaman Meunasah Gampong Sukaramai" },
        { label: "Peserta", val: "Seluruh warga 5 Jurong" },
        { label: "Ciri Khas", val: "Gotong royong memasak Kuah Beulangong" },
      ],
    },
    {
      id: "gotong-royong",
      tag: "Kebersihan & Fasilitas",
      judul: "Gotong Royong Meunasah & Saluran Lingkungan",
      ringkasan:
        "Aksi bersih massal membersihkan saluran air, jalan jurong, dan pekarangan Meunasah gampong guna mencegah genangan saat musim penghujan.",
      detail:
        "Kegiatan gotong royong dilaksanakan secara rutin setiap bulan oleh warga gampong di bawah koordinasi masing-masing Ulee Jurong. Fokus utama adalah pembersihan sedimen saluran drainase jalan utama, pemangkasan dahan pohon yang rawan mengganggu kabel penerangan jalan, serta pengecatan berkala pagar Meunasah. Pemuda dan kaum ibu saling berbagi peran menyiapkan peralatan dan konsumsi.",
      fakta: [
        { label: "Jadwal", val: "Minggu pertama setiap bulan" },
        { label: "Koordinator", val: "Ulee Jurong & Ketua Pemuda" },
        { label: "Peralatan", val: "Disediakan inventaris gampong" },
        { label: "Fokus", val: "Drainase & area publik gampong" },
      ],
    },
    {
      id: "posyandu",
      tag: "Kesehatan Masyarakat",
      judul: "Posyandu Balita & Posbindu Lansia Terpadu",
      ringkasan:
        "Pemeriksaan rutin tumbuh kembang balita, imunisasi dasar, penimbangan berat badan, serta skrining kesehatan berkala bagi warga lanjut usia.",
      detail:
        "Pelayanan kesehatan gampong dikelola oleh Kader Posyandu Sukaramai bekerja sama dengan petugas Puskesmas Kecamatan Baiturrahman. Selain pemantauan gizi dan pemberian makanan tambahan (PMT) bagi balita, posyandu juga membuka pos binaan terpadu (Posbindu) untuk pemeriksaan tekanan darah, gula darah, dan konsultasi kesehatan bagi lansia gampong.",
      fakta: [
        { label: "Jadwal", val: "Tanggal 12 setiap bulan" },
        { label: "Mitra", val: "Puskesmas Baiturrahman" },
        { label: "Sasaran", val: "Balita, ibu hamil, dan lansia" },
        { label: "Layanan", val: "Imunisasi, PMT gizi, tensi, gula darah" },
      ],
    },
  ];

  function initKegiatan() {
    const grid = document.getElementById("kegiatanGrid");
    const modal = document.getElementById("modal");
    const modalClose = document.getElementById("modalClose");
    const modalMeta = document.getElementById("modalMeta");
    const modalTitle = document.getElementById("modalTitle");
    const modalBody = document.getElementById("modalBody");
    const modalFacts = document.getElementById("modalFacts");
    if (!grid || !modal) return;

    // Render kartu
    grid.innerHTML = KEGIATAN_DATA.map(
      (k) => `
      <article class="kegiatan-card">
        <div>
          <span class="kegiatan-tag">${k.tag}</span>
          <h3>${k.judul}</h3>
          <p>${k.ringkasan}</p>
        </div>
        <button class="card-btn" data-id="${k.id}">Baca Rincian Kegiatan &rarr;</button>
      </article>
    `
    ).join("");

    function openModal(id) {
      const data = KEGIATAN_DATA.find((k) => k.id === id);
      if (!data) return;

      modalMeta.textContent = data.tag;
      modalTitle.textContent = data.judul;
      modalBody.innerHTML = `<p>${data.detail}</p>`;
      modalFacts.innerHTML = data.fakta
        .map((f) => `<div><dt>${f.label}</dt><dd>${f.val}</dd></div>`)
        .join("");

      modal.hidden = false;
      document.body.style.overflow = "hidden";
      modalClose.focus();
    }

    function closeModal() {
      modal.hidden = true;
      document.body.style.overflow = "";
    }

    grid.addEventListener("click", (e) => {
      const btn = e.target.closest(".card-btn");
      if (btn) openModal(btn.dataset.id);
    });

    if (modalClose) modalClose.addEventListener("click", closeModal);

    modal.addEventListener("click", (e) => {
      if (e.target.dataset.close === "true") closeModal();
    });

    window.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !modal.hidden) closeModal();
    });
  }

  /* ==========================================================================
     INISIALISASI SEMUA MODUL
     ========================================================================== */
  document.addEventListener("DOMContentLoaded", () => {
    // Tahun di footer dinamis
    const yearEl = document.getElementById("year");
    if (yearEl) yearEl.textContent = new Date().getFullYear();

    initNav();
    initTimeline();
    initCounters();
    initLayanan();
    initKegiatan();
  });
})();
