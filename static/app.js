/* ============================================================
   Memory Map — loading states & navigation feedback
   Progressive enhancement only: if JS is off, every link and
   form still works exactly as before.
   ============================================================ */
(function () {
  "use strict";

  /* ---- Top progress bar ------------------------------------ */
  var bar = null;
  var barTimers = [];

  function clearBarTimers() {
    barTimers.forEach(clearTimeout);
    barTimers = [];
  }

  function startProgress() {
    if (!bar) {
      bar = document.createElement("div");
      bar.className = "page-progress";
      document.body.appendChild(bar);
    }
    clearBarTimers();
    bar.classList.add("is-active");
    bar.style.width = "0";

    // Creep toward 90% so the bar always feels alive during the wait.
    barTimers.push(
      setTimeout(function () {
        bar.style.width = "45%";
      }, 20)
    );
    barTimers.push(
      setTimeout(function () {
        bar.style.width = "72%";
      }, 450)
    );
    barTimers.push(
      setTimeout(function () {
        bar.style.width = "90%";
      }, 1400)
    );
  }

  function stopProgress() {
    if (!bar) return;
    clearBarTimers();
    bar.style.width = "100%";
    barTimers.push(
      setTimeout(function () {
        bar.classList.remove("is-active");
        bar.style.width = "0";
      }, 280)
    );
  }

  /* ---- Button / link loading state -------------------------- */
  // NOTE: never set `disabled` on a submit button here. A disabled submitter
  // is excluded from the form payload, which would drop `name="reaction"` and
  // break the POST. `.is-loading` sets pointer-events:none, which already
  // prevents double submits.
  function setLoading(el, label) {
    if (!el || el.classList.contains("is-loading")) return;
    el.dataset.originalHtml = el.innerHTML;
    el.classList.add("is-loading");
    el.setAttribute("aria-busy", "true");

    // Lock the rendered size so swapping in the spinner doesn't reflow the row.
    var rect = el.getBoundingClientRect();
    el.style.minWidth = Math.ceil(rect.width) + "px";

    var inner = '<span class="btn-loading-inner"><span class="spinner"></span>';
    inner += label ? "<span>" + label + "</span>" : "";
    inner += "</span>";
    el.innerHTML = inner;
  }

  function clearLoading(el) {
    if (!el) return;
    if (el.dataset.originalHtml !== undefined) {
      el.innerHTML = el.dataset.originalHtml;
      delete el.dataset.originalHtml;
    }
    el.classList.remove("is-loading", "is-dimmed");
    el.removeAttribute("aria-busy");
    el.style.minWidth = "";
  }

  function resetAll() {
    document.querySelectorAll(".is-loading, .is-dimmed").forEach(clearLoading);
    stopProgress();
  }

  /* ---- "Generate playlist" / nav links ---------------------- */
  document.addEventListener("click", function (event) {
    var link = event.target.closest("a");
    if (!link) return;

    var href = link.getAttribute("href") || "";
    var external =
      link.target === "_blank" ||
      link.hasAttribute("download") ||
      href.indexOf("#") === 0 ||
      /^(https?:)?\/\//.test(href) ||
      /^(mailto:|tel:)/.test(href);
    if (external || event.metaKey || event.ctrlKey || event.shiftKey) return;

    startProgress();

    // Only the prominent action buttons get an inline spinner;
    // plain text links just drive the top bar.
    if (link.classList.contains("button-link")) {
      var label = /playlist/i.test(link.textContent) ? "Generating…" : "Loading…";
      setLoading(link, label);
    }
  });

  /* ---- Forms (save patient, reactions) ---------------------- */
  // Remember which submit button was pressed.
  document.addEventListener(
    "click",
    function (event) {
      var btn = event.target.closest(
        'button[type="submit"], input[type="submit"]'
      );
      if (btn && btn.form) btn.form._clickedSubmit = btn;
    },
    true
  );

  document.addEventListener("submit", function (event) {
    var form = event.target;
    if (!(form instanceof HTMLFormElement)) return;

    startProgress();

    var clicked = form._clickedSubmit;
    var isReaction = form.classList.contains("reaction-form");

    if (clicked) {
      // Reaction chips are small: spinner only, no label.
      setLoading(clicked, isReaction ? "" : "Saving…");
    }

    // Dim the sibling buttons visually — again without `disabled`, so the
    // form payload stays untouched.
    form.querySelectorAll("button").forEach(function (b) {
      if (b !== clicked) b.classList.add("is-dimmed");
    });
  });

  /* ---- Reset on load and on back/forward (bfcache) ---------- */
  window.addEventListener("pageshow", resetAll);
  window.addEventListener("load", stopProgress);
})();
