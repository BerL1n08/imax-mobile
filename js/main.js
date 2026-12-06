/* =========================================================
   IMax Mobile — interaktivlik
   ========================================================= */
(function () {
  "use strict";

  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));
  const fmt = (n) => Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, " ");
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  // IMax CRM manzili (index.html dagi <meta name="imax-crm">)
  const CRM = ((document.querySelector('meta[name="imax-crm"]') || {}).content || "").replace(/\/+$/, "");

  /* ---------- Mahsulotlar ro'yxati ----------
     Asosiy manba — IMax CRM (/api/products/). Quyidagi ro'yxat faqat zaxira:
     CRM vaqtincha ishlamasa, sayt shu ro'yxat bilan ochiladi. */
  const IMG = (src, w = 500) => !src ? "" : /^https?:\/\//.test(src) ? src.replace(/([?&]w=)\d+/, `$1${w}`).replace(/([?&]h=)\d+/, `$1${w}`) : `https://images.unsplash.com/${src}?auto=format&fit=crop&w=${w}&h=${w}&q=75`;
  let PRODUCTS = [
    { id: 1,  name: "iPhone 16 Pro Max uchun MagSafe g'ilof",  cat: "cases",      img: "photo-1760443728263-e77345f61eb8", price: 249000, old: 349000,  rating: 4.9, reviews: 482, tag: "-29%" },
    { id: 2,  name: "20W tez quvvatlagich (USB-C)",             cat: "charging",   img: "photo-1583863788434-e58a36330cf0", price: 199000, old: 249000,  rating: 4.8, reviews: 368, tag: "-20%" },
    { id: 3,  name: "USB-C kabel, to'qima (1.5 m)",            cat: "charging",   img: "photo-1595756630452-736bc8ef3693", price: 99000,  old: 149000,  rating: 4.7, reviews: 521, tag: "-34%" },
    { id: 4,  name: "Simsiz quloqchinlar (ANC, HiFi Sound)",    cat: "audio",      img: "photo-1572569511254-d8f925fe2cbb", price: 349000, old: 499000,  rating: 4.8, reviews: 674, tag: "-30%" },
    { id: 5,  name: "Avtomobil ushlagichi (360° aylanadi)",     cat: "car",        img: "photo-1764347923709-fc48487f2486", price: 129000, old: 199000,  rating: 4.6, reviews: 312, tag: "-35%" },
    { id: 6,  name: "Smart soat tasmasi (silikon)",             cat: "wearables",  img: "photo-1546868871-7041f2a55e12",    price: 149000, old: 249000,  rating: 4.7, reviews: 264, tag: "-40%" },
    { id: 7,  name: "Himoya oynasi 9H (to'liq ekran)",         cat: "protection", img: "photo-1784986717521-1171550e9208", price: 59000,  old: 89000,   rating: 4.8, reviews: 903, tag: "-33%" },
    { id: 8,  name: "Powerbank 20 000 mAh (PD 22.5W)",          cat: "charging",   img: "photo-1706275399494-fb26bbc5da63", price: 289000, old: 399000,  rating: 4.9, reviews: 415, tag: "Yangi", isNew: true },
    { id: 9,  name: "Simsiz quvvatlagich 15W",                  cat: "charging",   img: "photo-1591290619618-904f6dd935e3", price: 219000, old: 299000,  rating: 4.6, reviews: 198, tag: "-27%" },
    { id: 10, name: "Simsiz naushnik (ANC, 40 soat)",           cat: "audio",      img: "photo-1618366712010-f4ae9c647dcb", price: 599000, old: 799000,  rating: 4.8, reviews: 287, tag: "Yangi", isNew: true },
    { id: 11, name: "Aqlli soat Series Pro (AMOLED)",           cat: "wearables",  img: "photo-1579586337278-3befd40fd17a", price: 899000, old: 1199000, rating: 4.7, reviews: 156, tag: "-25%" },
    { id: 12, name: "Silikon g'iloflar (turli ranglar)",       cat: "cases",      img: "photo-1535157412991-2ef801c1748b", price: 179000, old: 229000,  rating: 4.7, reviews: 233, tag: "-22%" },
  ];

  /* Muddatli to'lov: oylar soni → ustama foizi (shu yerdan sozlang) */
  const MARKUP = { 3: 0, 6: 0, 12: 12, 24: 24 };

  const INITIAL_VISIBLE = 8;

  /* ---------- Xavfsiz localStorage ---------- */
  const store = {
    get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* ignore */ } },
  };

  /* ---------- Toast ---------- */
  const toastEl = $("#toast");
  let toastTimer;
  function toast(msg) {
    toastEl.textContent = msg;
    toastEl.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove("show"), 2600);
  }

  /* ---------- Header: scroll holati, faol menyu, yuqoriga tugmasi ---------- */
  const header = $("#header");
  const toTop = $("#toTop");
  const navLinks = $$(".nav__link");
  const sections = navLinks.map((a) => $(a.getAttribute("href"))).filter(Boolean);

  function onScroll() {
    const y = window.scrollY;
    header.classList.toggle("scrolled", y > 20);
    toTop.classList.toggle("show", y > 700);

    const mark = y + window.innerHeight * 0.35;
    let current = sections[0];
    // yashirin bo'limlarni (desktopda kategoriyalar) hisobga olmaymiz
    sections.forEach((s) => { if (s.offsetParent !== null && s.offsetTop <= mark) current = s; });
    navLinks.forEach((a) => a.classList.toggle("active", current && a.getAttribute("href") === "#" + current.id));
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();
  toTop.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));

  /* ---------- Mobil menyu ---------- */
  const burger = $("#burger");
  const nav = $("#nav");
  const overlay = $("#overlay");

  function closeMenu() {
    nav.classList.remove("open");
    burger.classList.remove("open");
    burger.setAttribute("aria-expanded", "false");
    document.body.classList.remove("menu-open");
    if (!cart.classList.contains("open")) { overlay.classList.remove("show"); document.body.classList.remove("no-scroll"); }
  }
  burger.addEventListener("click", () => {
    const open = !nav.classList.contains("open");
    nav.classList.toggle("open", open);
    burger.classList.toggle("open", open);
    burger.setAttribute("aria-expanded", String(open));
    document.body.classList.toggle("menu-open", open);
    overlay.classList.toggle("show", open);
    document.body.classList.toggle("no-scroll", open);
  });
  $$("a", nav).forEach((a) => a.addEventListener("click", closeMenu));

  /* ---------- Tungi / kunduzgi rejim ---------- */
  const root = document.documentElement;
  const metaTheme = document.querySelector('meta[name="theme-color"]');
  function applyTheme(t) {
    root.setAttribute("data-theme", t);
    if (metaTheme) metaTheme.setAttribute("content", t === "dark" ? "#0b0d11" : "#ffffff");
  }
  applyTheme(root.getAttribute("data-theme") || "light");
  $("#themeToggle").addEventListener("click", () => {
    const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
    applyTheme(next);
    store.set("imax_theme", next);
    toast(next === "dark" ? "Tungi rejim yoqildi 🌙" : "Kunduzgi rejim yoqildi ☀️");
  });
  // foydalanuvchi o'zi tanlamagan bo'lsa, qurilma sozlamasiga ergashamiz
  if (window.matchMedia) {
    matchMedia("(prefers-color-scheme: dark)").addEventListener("change", (e) => {
      if (store.get("imax_theme", null) === null) applyTheme(e.matches ? "dark" : "light");
    });
  }

  /* ---------- Qidiruv ---------- */
  const searchPanel = $("#searchPanel");
  const searchInput = $("#searchInput");
  $("#searchToggle").addEventListener("click", () => {
    searchPanel.classList.toggle("open");
    if (searchPanel.classList.contains("open")) setTimeout(() => searchInput.focus(), 200);
  });
  $("#searchForm").addEventListener("submit", (e) => {
    e.preventDefault();
    query = searchInput.value.trim().toLowerCase();
    filter = "all";
    showAll = true;
    $$(".tab").forEach((t) => t.classList.toggle("active", t.dataset.filter === "all"));
    $$("#catnav a").forEach((a) => a.classList.remove("active"));
    renderProducts();
    $("#products").scrollIntoView({ behavior: "smooth" });
  });
  searchInput.addEventListener("input", () => {
    if (searchInput.value.trim() === "" && query) { query = ""; renderProducts(); }
  });

  /* ---------- Mahsulotlar ---------- */
  const grid = $("#productGrid");
  const showMoreBtn = $("#showMore");
  const emptyNote = $("#emptyNote");
  let filter = "all";
  let query = "";
  let showAll = false;
  let favs = store.get("imax_favs", []);

  function stars(r) {
    const full = Math.round(r);
    return "★".repeat(full) + "☆".repeat(5 - full);
  }

  function productCard(p, i) {
    const fav = favs.includes(p.id);
    const out = p.inStock === false;
    const tag = out ? "Sotuvda yo'q" : p.tag;
    return `
      <article class="product${out ? " product--out" : ""}" style="animation-delay:${i * 40}ms">
        <div class="product__img">
          ${tag ? `<span class="product__tag${p.isNew && !out ? " product__tag--new" : ""}${out ? " product__tag--out" : ""}">${esc(tag)}</span>` : ""}
          <button class="product__fav${fav ? " on" : ""}" data-fav="${p.id}" aria-label="Sevimlilarga qo'shish"><svg><use href="#u-heart"/></svg></button>
          <img src="${esc(IMG(p.img))}" alt="${esc(p.name)}" loading="lazy" width="500" height="500">
        </div>
        <h3 class="product__name">${esc(p.name)}</h3>
        ${p.reviews ? `<div class="product__rating"><span class="stars">${stars(p.rating)}</span>(${p.reviews})</div>` : ""}
        <div class="product__bottom">
          <div class="product__price">
            <strong>${fmt(p.price)} so'm</strong>
            ${p.old ? `<s>${fmt(p.old)} so'm</s>` : ""}
          </div>
          <button class="add-btn" data-add="${p.id}" aria-label="Savatga qo'shish"${out ? " disabled" : ""}><svg><use href="#u-cart"/></svg></button>
        </div>
      </article>`;
  }

  function renderProducts() {
    let list = PRODUCTS.filter((p) => filter === "all" || p.cat === filter);
    if (query) list = list.filter((p) => p.name.toLowerCase().includes(query));
    const visible = showAll ? list : list.slice(0, INITIAL_VISIBLE);
    grid.innerHTML = visible.map(productCard).join("");
    emptyNote.hidden = list.length > 0;
    showMoreBtn.parentElement.hidden = showAll || list.length <= INITIAL_VISIBLE;
  }

  $("#tabs").addEventListener("click", (e) => {
    const btn = e.target.closest(".tab");
    if (!btn) return;
    setFilter(btn.dataset.filter);
  });

  function setFilter(f) {
    filter = f;
    query = "";
    searchInput.value = "";
    showAll = false;
    $$(".tab").forEach((t) => t.classList.toggle("active", t.dataset.filter === f));
    $$("#catnav a").forEach((a) => a.classList.toggle("active", a.dataset.filter === f));
    renderProducts();
  }

  $$(".cat-card, #catnav a").forEach((c) => c.addEventListener("click", () => setFilter(c.dataset.filter)));

  // Kategoriyalar navbari sig'masa — chetini xiralashtiramiz (yonga suriladi)
  const catnav = $("#catnav");
  function checkCatnav() {
    const over = catnav.scrollWidth > catnav.clientWidth + 1;
    catnav.classList.toggle("is-overflow", over);
    catnav.classList.toggle("at-end", over && catnav.scrollLeft + catnav.clientWidth >= catnav.scrollWidth - 2);
  }
  catnav.addEventListener("scroll", checkCatnav, { passive: true });
  window.addEventListener("resize", checkCatnav);
  window.addEventListener("load", checkCatnav);
  checkCatnav();

  showMoreBtn.addEventListener("click", () => { showAll = true; renderProducts(); });

  grid.addEventListener("click", (e) => {
    const add = e.target.closest("[data-add]");
    const favBtn = e.target.closest("[data-fav]");
    if (add) {
      addToCart(Number(add.dataset.add));
      add.classList.add("added");
      setTimeout(() => add.classList.remove("added"), 900);
    }
    if (favBtn) {
      const id = Number(favBtn.dataset.fav);
      favs = favs.includes(id) ? favs.filter((x) => x !== id) : [...favs, id];
      store.set("imax_favs", favs);
      favBtn.classList.toggle("on", favs.includes(id));
      toast(favs.includes(id) ? "Sevimlilarga qo'shildi ❤" : "Sevimlilardan olib tashlandi");
    }
  });

  renderProducts();

  /* ---------- Savat ---------- */
  const cart = $("#cart");
  const cartBody = $("#cartBody");
  const cartCount = $("#cartCount");
  let cartItems = store.get("imax_cart", []); // [{id, qty}]

  function openCart() {
    cart.classList.add("open");
    cart.setAttribute("aria-hidden", "false");
    overlay.classList.add("show");
    document.body.classList.add("no-scroll");
  }
  function closeCart() {
    cart.classList.remove("open");
    cart.setAttribute("aria-hidden", "true");
    if (!nav.classList.contains("open")) { overlay.classList.remove("show"); document.body.classList.remove("no-scroll"); }
  }
  $("#cartOpen").addEventListener("click", openCart);
  $("#cartClose").addEventListener("click", closeCart);
  overlay.addEventListener("click", () => { closeCart(); closeMenu(); });

  function addToCart(id) {
    const prod = PRODUCTS.find((x) => x.id === id);
    if (!prod || prod.inStock === false) { toast("Bu mahsulot hozir sotuvda yo'q"); return; }
    const item = cartItems.find((x) => x.id === id);
    if (item) item.qty++; else cartItems.push({ id, qty: 1 });
    saveCart();
    const p = PRODUCTS.find((x) => x.id === id);
    toast(`"${p.name}" savatga qo'shildi`);
    cartCount.classList.remove("bump"); void cartCount.offsetWidth; cartCount.classList.add("bump");
  }

  function saveCart() { store.set("imax_cart", cartItems); renderCart(); updateFormCart(); }

  // Aloqa formasida: savatdagi mahsulotlar ariza bilan birga yuborilishini ko'rsatish
  function updateFormCart() {
    const el = $("#formCart");
    if (!el) return;
    const count = cartItems.reduce((s, x) => s + x.qty, 0);
    const total = cartItems.reduce((s, x) => s + x.qty * (PRODUCTS.find((p) => p.id === x.id) || { price: 0 }).price, 0);
    el.hidden = !count;
    el.textContent = count ? `🛒 Savatdagi ${count} ta mahsulot (${fmt(total)} so'm) ariza bilan birga yuboriladi.` : "";
  }

  function renderCart() {
    const count = cartItems.reduce((s, x) => s + x.qty, 0);
    const total = cartItems.reduce((s, x) => s + x.qty * (PRODUCTS.find((p) => p.id === x.id) || { price: 0 }).price, 0);
    cartCount.textContent = count;
    $("#cartHeadCount").textContent = `(${count})`;
    $("#cartTotal").textContent = `${fmt(total)} so'm`;

    if (!cartItems.length) {
      cartBody.innerHTML = `<div class="cart__empty"><svg><use href="#u-cart"/></svg><p>Savatingiz hozircha bo'sh</p></div>`;
      return;
    }
    cartBody.innerHTML = cartItems.map((x) => {
      const p = PRODUCTS.find((pp) => pp.id === x.id);
      if (!p) return "";
      return `
        <div class="cart-item">
          <div class="cart-item__img"><img src="${esc(IMG(p.img, 160))}" alt="" width="70" height="70"></div>
          <div>
            <h4>${esc(p.name)}</h4>
            <div class="cart-item__price">${fmt(p.price)} so'm</div>
            <div class="qty"><button data-dec="${p.id}" aria-label="Kamaytirish">−</button><span>${x.qty}</span><button data-inc="${p.id}" aria-label="Ko'paytirish">+</button></div>
          </div>
          <button class="cart-item__remove" data-del="${p.id}" aria-label="O'chirish"><svg><use href="#u-close"/></svg></button>
        </div>`;
    }).join("");
  }

  cartBody.addEventListener("click", (e) => {
    const inc = e.target.closest("[data-inc]");
    const dec = e.target.closest("[data-dec]");
    const del = e.target.closest("[data-del]");
    if (inc) { cartItems.find((x) => x.id === +inc.dataset.inc).qty++; }
    if (dec) {
      const it = cartItems.find((x) => x.id === +dec.dataset.dec);
      it.qty--; if (it.qty < 1) cartItems = cartItems.filter((x) => x !== it);
    }
    if (del) { cartItems = cartItems.filter((x) => x.id !== +del.dataset.del); }
    if (inc || dec || del) saveCart();
  });

  $("#checkout").addEventListener("click", () => {
    if (!cartItems.length) { toast("Avval savatga mahsulot qo'shing"); return; }
    closeCart();
    toast("Rahmat! Buyurtmani tasdiqlash uchun aloqa formasini to'ldiring");
    $("#cTopic").value = "Buyurtma berish";
    updateFormCart();
    setTimeout(() => $("#contact").scrollIntoView({ behavior: "smooth" }), 400);
  });

  renderCart();

  /* ---------- Aksiya countdown (har hafta yakshanba 23:59 gacha) ---------- */
  const cdEls = {};
  $$("[data-cd]").forEach((el) => { cdEls[el.dataset.cd] = el; });
  function nextDeadline() {
    const d = new Date();
    const end = new Date(d.getFullYear(), d.getMonth(), d.getDate() + ((7 - d.getDay()) % 7), 23, 59, 59);
    return end;
  }
  let deadline = nextDeadline();
  function tick() {
    let diff = deadline - new Date();
    if (diff <= 0) { deadline = nextDeadline(); diff = deadline - new Date(); }
    const s = Math.floor(diff / 1000);
    const pad = (n) => String(n).padStart(2, "0");
    cdEls.d.textContent = pad(Math.floor(s / 86400));
    cdEls.h.textContent = pad(Math.floor((s % 86400) / 3600));
    cdEls.m.textContent = pad(Math.floor((s % 3600) / 60));
    cdEls.s.textContent = pad(s % 60);
  }
  tick();
  setInterval(tick, 1000);

  /* ---------- Muddatli to'lov kalkulyatori ---------- */
  const priceInput = $("#calcPrice");
  let months = 6;
  function calc() {
    const price = Number(priceInput.value);
    const pct = MARKUP[months] || 0;
    const monthly = (price * (1 + pct / 100)) / months;
    $("#calcPriceOut").textContent = fmt(price);
    $("#calcMonthly").textContent = fmt(Math.ceil(monthly / 1000) * 1000);
    $("#calcBadge").textContent = pct === 0 ? "0% ustama" : `+${pct}% ustama`;
    const p = ((price - priceInput.min) / (priceInput.max - priceInput.min)) * 100;
    priceInput.style.setProperty("--p", p + "%");
  }
  priceInput.addEventListener("input", calc);
  $("#calcMonths").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    months = Number(b.dataset.m);
    $$("#calcMonths button").forEach((x) => x.classList.toggle("active", x === b));
    calc();
  });
  calc();

  /* ---------- Sharhlar slayderi ---------- */
  const track = $("#revTrack");
  const slides = $$(".review", track);
  const dotsWrap = $("#revDots");
  let idx = 0;
  let autoTimer;

  function perView() {
    if (window.innerWidth <= 768) return 1;
    if (window.innerWidth <= 1024) return 2;
    return 3;
  }
  function maxIdx() { return Math.max(0, slides.length - perView()); }

  function buildDots() {
    dotsWrap.innerHTML = "";
    for (let i = 0; i <= maxIdx(); i++) {
      const b = document.createElement("button");
      b.setAttribute("aria-label", `${i + 1}-sharh`);
      b.addEventListener("click", () => { go(i); restartAuto(); });
      dotsWrap.appendChild(b);
    }
  }
  function go(i) {
    const m = maxIdx();
    idx = i > m ? 0 : i < 0 ? m : i;
    const gap = parseFloat(getComputedStyle(track).gap) || 0;
    const w = slides[0].getBoundingClientRect().width + gap;
    track.style.transform = `translateX(${-idx * w}px)`;
    $$("button", dotsWrap).forEach((d, k) => d.classList.toggle("active", k === idx));
  }
  function restartAuto() { clearInterval(autoTimer); autoTimer = setInterval(() => go(idx + 1), 5000); }

  $("#revPrev").addEventListener("click", () => { go(idx - 1); restartAuto(); });
  $("#revNext").addEventListener("click", () => { go(idx + 1); restartAuto(); });

  // Telefon uchun swipe
  let startX = null;
  track.addEventListener("touchstart", (e) => { startX = e.touches[0].clientX; }, { passive: true });
  track.addEventListener("touchend", (e) => {
    if (startX === null) return;
    const dx = e.changedTouches[0].clientX - startX;
    if (Math.abs(dx) > 40) { go(idx + (dx < 0 ? 1 : -1)); restartAuto(); }
    startX = null;
  });

  let resizeTimer;
  window.addEventListener("resize", () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => { buildDots(); go(Math.min(idx, maxIdx())); }, 150);
  });
  buildDots();
  go(0);
  restartAuto();

  /* ---------- FAQ akkordeon ---------- */
  $$(".faq__item").forEach((item) => {
    const q = $(".faq__q", item);
    q.addEventListener("click", () => {
      const open = !item.classList.contains("open");
      $$(".faq__item").forEach((x) => { x.classList.remove("open"); $(".faq__q", x).setAttribute("aria-expanded", "false"); });
      item.classList.toggle("open", open);
      q.setAttribute("aria-expanded", String(open));
    });
  });

  /* ---------- Aloqa formasi ---------- */
  const form = $("#contactForm");
  const formMsg = $("#formMsg");
  const phoneInput = $("#cPhone");

  phoneInput.addEventListener("focus", () => { if (!phoneInput.value) phoneInput.value = "+998 "; });
  phoneInput.addEventListener("input", () => {
    let d = phoneInput.value.replace(/\D/g, "");
    if (!d.startsWith("998")) d = "998" + d;
    d = d.slice(0, 12);
    const p = [d.slice(0, 3), d.slice(3, 5), d.slice(5, 8), d.slice(8, 10), d.slice(10, 12)].filter(Boolean);
    phoneInput.value = "+" + p.join(" ");
  });

  updateFormCart();

  // Yangi ariza yozila boshlaganda oldingi "Rahmat..." yoki xato xabarini o'chirish
  form.addEventListener("input", () => {
    if (formMsg.textContent && !form.querySelector("button[type=submit]").disabled) {
      formMsg.className = "form-msg";
      formMsg.textContent = "";
    }
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const name = $("#cName");
    const nameOk = name.value.trim().length >= 2;
    const phoneOk = phoneInput.value.replace(/\D/g, "").length === 12;
    name.parentElement.classList.toggle("error", !nameOk);
    phoneInput.parentElement.classList.toggle("error", !phoneOk);
    if (!nameOk || !phoneOk) {
      formMsg.className = "form-msg err";
      formMsg.textContent = !nameOk ? "Iltimos, ismingizni kiriting." : "Telefon raqamni to'liq kiriting.";
      return;
    }
    // Arizani (savat bilan birga) IMax CRM ga yuborish
    const submitBtn = form.querySelector("button[type=submit]");
    const payload = {
      name: name.value.trim(),
      phone: phoneInput.value,
      topic: $("#cTopic").value,
      message: $("#cMsg").value.trim(),
      cart: cartItems.map((x) => ({ id: x.id, qty: x.qty })),
      website: form.elements.website ? form.elements.website.value : "",
    };
    submitBtn.disabled = true;
    formMsg.className = "form-msg";
    formMsg.textContent = "Yuborilmoqda...";
    try {
      const res = await fetch(`${CRM}/api/leads/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.error || "server");
      formMsg.className = "form-msg ok";
      formMsg.textContent = `Rahmat, ${payload.name}! Arizangiz qabul qilindi. Tez orada bog'lanamiz.`;
      form.reset();
      if (payload.cart.length) { cartItems = []; saveCart(); }
    } catch (err) {
      formMsg.className = "form-msg err";
      formMsg.textContent = err.message && err.message !== "server" && err.message !== "Failed to fetch"
        ? err.message
        : "Ariza yuborilmadi. Iltimos, qayta urinib ko'ring yoki +998 90 000 00 00 ga qo'ng'iroq qiling.";
    } finally {
      submitBtn.disabled = false;
    }
  });

  /* ---------- Video modal ---------- */
  const modal = $("#videoModal");
  const openModal = () => { modal.classList.add("open"); modal.setAttribute("aria-hidden", "false"); document.body.classList.add("no-scroll"); };
  const closeModal = () => { modal.classList.remove("open"); modal.setAttribute("aria-hidden", "true"); document.body.classList.remove("no-scroll"); };
  $("#videoOpen").addEventListener("click", openModal);
  $("#videoClose").addEventListener("click", closeModal);
  modal.addEventListener("click", (e) => { if (e.target === modal) closeModal(); });

  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    closeModal(); closeCart(); closeMenu();
    searchPanel.classList.remove("open");
  });

  /* ---------- Scroll animatsiyalar + hisoblagichlar ---------- */
  function countUp(el) {
    const target = parseFloat(el.dataset.count);
    const dec = Number(el.dataset.decimals || 0);
    const suffix = el.dataset.suffix || "";
    const dur = 1600;
    const t0 = performance.now();
    function step(t) {
      const k = Math.min(1, (t - t0) / dur);
      const v = target * (1 - Math.pow(1 - k, 3));
      el.textContent = (dec ? v.toFixed(dec) : fmt(v)) + suffix;
      if (k < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((en) => {
        if (!en.isIntersecting) return;
        const el = en.target;
        el.classList.add("in");
        // animatsiyadan keyin kechikishni olib tashlaymiz (hover effektlar tez ishlashi uchun)
        setTimeout(() => { el.style.transitionDelay = ""; }, 1200);
        $$("[data-count]", el).forEach(countUp);
        io.unobserve(en.target);
      });
    }, { threshold: 0.12, rootMargin: "0px 0px -40px 0px" });
    $$(".reveal").forEach((el, i) => {
      // bir qatordagi elementlar ketma-ket chiqishi uchun
      el.style.transitionDelay = (el.parentElement.children.length > 2 ? (Array.from(el.parentElement.children).indexOf(el) % 6) * 70 : 0) + "ms";
      io.observe(el);
    });
  } else {
    $$(".reveal").forEach((el) => el.classList.add("in"));
    $$("[data-count]").forEach(countUp);
  }

  /* ---------- Mahsulotlarni CRM dan yuklash ---------- */
  async function loadProducts() {
    if (!CRM) return;
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 6000);
    try {
      const res = await fetch(`${CRM}/api/products/`, { signal: ctrl.signal });
      const data = await res.json();
      if (!res.ok || !Array.isArray(data.products) || !data.products.length) return;
      PRODUCTS = data.products;
      // Savatda o'chirilgan mahsulotlar qolib ketmasin
      const before = cartItems.length;
      cartItems = cartItems.filter((x) => PRODUCTS.some((p) => p.id === x.id));
      if (cartItems.length !== before) store.set("imax_cart", cartItems);
      renderProducts();
      renderCart();
      updateFormCart();
    } catch (e) {
      /* CRM javob bermasa — zaxira ro'yxat bilan qolamiz */
    } finally {
      clearTimeout(timer);
    }
  }
  loadProducts();

  $("#year").textContent = new Date().getFullYear();
})();
