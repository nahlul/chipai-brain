(function(){
  "use strict";
  const $ = (id) => document.getElementById(id);

  const PROF_META = {
    akademik: { label: "Institusi Akademik", sub: "Dipakai pada surat, transkrip, dan kuitansi akademik." },
    sertifikat: { label: "Lembaga Sertifikasi", sub: "Dipakai pada sertifikat dan kartu identitas." },
    bisnis: { label: "Entitas Bisnis", sub: "Dipakai pada invoice, kuitansi, dan penawaran." },
  };
  const PROF_FIELDS = [
    { k: "name", lb: "Nama Institusi" },
    { k: "unit", lb: "Unit / Divisi" },
    { k: "code", lb: "Kode Singkat (untuk nomor dokumen)" },
    { k: "address", lb: "Alamat" },
    { k: "contact", lb: "Kontak (telp · email · web)" },
    { k: "signer_name", lb: "Nama Penandatangan" },
    { k: "signer_title", lb: "Jabatan Penandatangan" },
    { k: "signer_id", lb: "NIP / ID Penandatangan" },
    { k: "bank_info", lb: "Info Pembayaran (opsional)", type: "textarea" },
  ];

  let revTarget = null;
  let profilesCache = {};

  function toast(msg, isErr) {
    const t = $("toast");
    t.textContent = msg;
    t.className = "toast show" + (isErr ? " err" : "");
    clearTimeout(t._h);
    t._h = setTimeout(() => { t.className = "toast"; }, 3400);
  }
  const esc = (s) => String(s ?? "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");

  async function api(url, opts = {}) {
    const res = await fetch(url, opts);
    if (res.status === 401) { showGate(); throw new Error("Sesi berakhir."); }
    return res;
  }

  function showGate() {
    $("gate").classList.remove("hidden");
    $("app").classList.add("hidden");
  }
  function showApp() {
    $("gate").classList.add("hidden");
    $("app").classList.remove("hidden");
  }

  // ---------------- auth ----------------
  async function checkSession() {
    const r = await fetch("/api/admin/me");
    if (r.ok) { showApp(); loadStats(); loadDocs(); return; }
    showGate();
  }

  $("gate-btn").addEventListener("click", async () => {
    const tok = $("gate-token").value.trim();
    if (!tok) { $("gate-err").textContent = "Token wajib diisi."; return; }
    $("gate-btn").disabled = true;
    $("gate-err").textContent = "";
    try {
      const r = await fetch("/api/admin/login", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token: tok }),
      });
      if (!r.ok) { const d = await r.json().catch(() => ({})); throw new Error(d.detail || "Token salah."); }
      showApp(); loadStats(); loadDocs();
    } catch (e) { $("gate-err").textContent = e.message; }
    finally { $("gate-btn").disabled = false; }
  });
  $("gate-token").addEventListener("keydown", (e) => { if (e.key === "Enter") $("gate-btn").click(); });

  $("btn-logout").addEventListener("click", async () => {
    await fetch("/api/admin/logout", { method: "POST" });
    showGate();
  });

  // ---------------- tabs ----------------
  document.querySelectorAll(".tabs button").forEach((b) => {
    b.addEventListener("click", () => {
      document.querySelectorAll(".tabs button").forEach((x) => x.classList.remove("active"));
      b.classList.add("active");
      const tab = b.dataset.tab;
      $("tab-docs").classList.toggle("hidden", tab !== "docs");
      $("tab-prof").classList.toggle("hidden", tab !== "prof");
      if (tab === "prof") loadProfiles();
    });
  });

  // ---------------- stats & list ----------------
  async function loadStats() {
    try {
      const r = await api("/api/stats");
      const j = await r.json();
      $("s-total").textContent = j.total ?? 0;
      $("s-valid").textContent = j.valid ?? 0;
      $("s-rev").textContent = j.revoked ?? 0;
      $("s-ak").textContent = j.akademik ?? 0;
      $("s-sr").textContent = j.sertifikat ?? 0;
      $("s-bs").textContent = j.bisnis ?? 0;
    } catch {}
  }

  function fmtTime(iso) {
    try {
      return new Date(iso).toLocaleString("id-ID", { hour12: false, day: "2-digit", month: "short",
        year: "numeric", hour: "2-digit", minute: "2-digit" });
    } catch { return iso; }
  }

  async function loadDocs() {
    const p = new URLSearchParams();
    const q = $("f-q").value.trim();
    if (q) p.set("q", q);
    if ($("f-cat").value) p.set("category", $("f-cat").value);
    if ($("f-status").value) p.set("status", $("f-status").value);
    p.set("limit", "200");

    try {
      const r = await api("/api/documents?" + p.toString());
      const j = await r.json();
      const docs = j.documents || [];
      const host = $("list");

      if (!docs.length) {
        host.innerHTML = `<div class="empty"><strong>Belum ada dokumen</strong>
          Buat dokumen pertama Anda di Studio, atau ubah filter pencarian.</div>`;
        return;
      }

      host.innerHTML = docs.map((d) => {
        const revoked = d.status === "REVOKED";
        return `<div class="doc">
          <div>
            <div class="h">
              <span class="serial">${esc(d.serial_number)}</span>
              <span class="badge ${revoked ? "rev" : "ok"}">${revoked ? "DICABUT" : "VALID"}</span>
              <span class="badge">${esc(d.category)}</span>
            </div>
            <div class="t"><b>${esc(d.recipient_name)}</b> · ${esc(d.title)}</div>
            <div class="m">
              <span>${esc(d.recipient_id || "—")}</span>
              <span>${esc(fmtTime(d.issued_at))}</span>
              ${revoked ? `<span style="color:#FCA5A5">${esc(d.revoked_reason || "")}</span>` : ""}
            </div>
          </div>
          <div class="acts">
            <a class="btn-ghost btn-sm" style="padding:6px 10px;border-radius:7px;border:1px solid var(--border-strong);
               color:var(--text);text-decoration:none" href="${esc(d.download_url)}" target="_blank">PDF</a>
            <a class="btn-ghost btn-sm" style="padding:6px 10px;border-radius:7px;border:1px solid var(--border-strong);
               color:var(--text);text-decoration:none" href="${esc(d.verify_url)}" target="_blank">Verifikasi</a>
            <button class="btn-ghost btn-sm" data-edit="${esc(d.id)}">Edit</button>
            <button class="btn-ghost btn-sm" data-reissue="${esc(d.id)}">Terbitkan Ulang</button>
            ${revoked
              ? `<button class="btn-ghost btn-sm" data-restore="${esc(d.id)}">Aktifkan</button>`
              : `<button class="btn-danger btn-sm" data-revoke="${esc(d.id)}">Cabut</button>`}
            <button class="btn-danger btn-sm" data-del="${esc(d.id)}">Hapus</button>
          </div>
        </div>`;
      }).join("");

      host.querySelectorAll("[data-reissue]").forEach((b) => {
        b.addEventListener("click", async () => {
          if (!confirm("Terbitkan ulang dokumen ini dengan nomor serial baru?")) return;
          const r2 = await api(`/api/documents/${b.dataset.reissue}/reissue`, { method: "POST" });
          const j2 = await r2.json();
          if (!r2.ok) { toast(j2.detail || "Gagal", true); return; }
          toast("Diterbitkan ulang: " + j2.document.serial_number);
          loadDocs(); loadStats();
        });
      });

      host.querySelectorAll("[data-restore]").forEach((b) => {
        b.addEventListener("click", async () => {
          const r2 = await api(`/api/documents/${b.dataset.restore}/restore`, { method: "POST" });
          if (!r2.ok) { toast("Gagal mengaktifkan", true); return; }
          toast("Dokumen diaktifkan kembali.");
          loadDocs(); loadStats();
        });
      });

      host.querySelectorAll("[data-revoke]").forEach((b) => {
        b.addEventListener("click", () => {
          revTarget = b.dataset.revoke;
          $("rev-reason").value = "";
          $("rev-modal").classList.add("show");
        });
      });

      host.querySelectorAll("[data-del]").forEach((b) => {
        b.addEventListener("click", async () => {
          if (!confirm("Hapus permanen dokumen ini beserta file PDF-nya?")) return;
          const r2 = await api(`/api/documents/${b.dataset.del}`, { method: "DELETE" });
          if (!r2.ok) { toast("Gagal menghapus", true); return; }
          toast("Dokumen dihapus.");
          loadDocs(); loadStats();
        });
      });

      host.querySelectorAll("[data-edit]").forEach((b) => {
        b.addEventListener("click", () => {
          location.href = `/app?load=${encodeURIComponent(b.dataset.edit)}`;
        });
      });
    } catch (e) {
      toast(e.message, true);
    }
  }

  $("btn-refresh").addEventListener("click", () => { loadStats(); loadDocs(); toast("Data dimuat ulang."); });
  ["f-q", "f-cat", "f-status"].forEach((id) => {
    const el = $(id);
    const ev = id === "f-q" ? "input" : "change";
    let timer;
    el.addEventListener(ev, () => {
      clearTimeout(timer);
      timer = setTimeout(() => loadDocs(), id === "f-q" ? 320 : 60);
    });
  });

  // ---------------- revoke modal ----------------
  $("rev-cancel").addEventListener("click", () => $("rev-modal").classList.remove("show"));
  $("rev-ok").addEventListener("click", async () => {
    if (!revTarget) return;
    const r = await api(`/api/documents/${revTarget}/revoke`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ reason: $("rev-reason").value.trim() || "Dicabut oleh administrator" }),
    });
    if (!r.ok) { toast("Gagal mencabut", true); return; }
    $("rev-modal").classList.remove("show");
    toast("Dokumen dicabut.");
    loadDocs(); loadStats();
  });

  // ---------------- profil institusi ----------------
  async function loadProfiles() {
    try {
      const r = await api("/api/profiles");
      const j = await r.json();
      profilesCache = j.profiles || {};
      renderProfiles();
    } catch (e) { toast(e.message, true); }
  }

  function renderProfiles() {
    const grid = $("prof-grid");
    grid.innerHTML = Object.entries(PROF_META).map(([key, meta]) => {
      const p = profilesCache[key] || {};
      const logo = p.logo_url ? `<img src="${esc(p.logo_url)}" alt="logo">` : `<div class="ph">LOGO</div>`;
      const fields = PROF_FIELDS.map((f) => {
        const val = esc(p[f.k] || "");
        if (f.type === "textarea") {
          return `<label class="f"><span class="lb">${f.lb}</span>
            <textarea data-pk="${key}" data-fk="${f.k}" rows="2">${val}</textarea></label>`;
        }
        return `<label class="f"><span class="lb">${f.lb}</span>
          <input type="text" data-pk="${key}" data-fk="${f.k}" value="${val}"></label>`;
      }).join("");

      return `<div class="pcard">
        <h3>${meta.label}</h3>
        <p class="sub">${meta.sub}</p>
        <div class="lg">${logo}
          <div style="flex:1">
            <input type="file" accept="image/*" data-logo="${key}" style="font-size:11.5px">
          </div>
        </div>
        ${fields}
        <button class="btn-primary btn-sm" data-save="${key}">Simpan Profil</button>
      </div>`;
    }).join("");

    grid.querySelectorAll("[data-save]").forEach((b) => {
      b.addEventListener("click", async () => {
        const key = b.dataset.save;
        const data = {};
        grid.querySelectorAll(`[data-pk="${key}"]`).forEach((el) => {
          data[el.dataset.fk] = el.value;
        });
        b.disabled = true;
        try {
          const r = await api(`/api/profiles/${key}`, {
            method: "PUT", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ data }),
          });
          if (!r.ok) throw new Error("Gagal menyimpan");
          toast("Profil " + PROF_META[key].label + " disimpan.");
          loadProfiles();
        } catch (e) { toast(e.message, true); }
        finally { b.disabled = false; }
      });
    });

    grid.querySelectorAll("[data-logo]").forEach((inp) => {
      inp.addEventListener("change", async () => {
        const key = inp.dataset.logo;
        const f = inp.files[0];
        if (!f) return;
        const fd = new FormData();
        fd.append("file", f);
        try {
          const r = await api(`/api/upload/logo/${key}`, { method: "POST", body: fd });
          const j = await r.json();
          if (!r.ok) throw new Error(j.detail || "Gagal unggah logo");
          toast("Logo diperbarui.");
          loadProfiles();
        } catch (e) { toast(e.message, true); }
      });
    });
  }

  checkSession();
})();