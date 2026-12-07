/* Theme toggle, mobile nav, kanban drag & drop, inline formset rows. No dependencies. */
(function () {
  "use strict";
  var root = document.documentElement;

  function setTheme(t) {
    root.setAttribute("data-theme", t);
    try { localStorage.setItem("crm-theme", t); } catch (e) { /* storage may be blocked */ }
  }
  document.querySelectorAll("[data-theme-toggle]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      setTheme(root.getAttribute("data-theme") === "dark" ? "light" : "dark");
    });
  });

  var burger = document.querySelector("[data-nav-toggle]");
  if (burger) burger.addEventListener("click", function () { document.body.classList.toggle("nav-open"); });
  document.addEventListener("click", function (e) {
    if (document.body.classList.contains("nav-open") && !e.target.closest(".sidebar") && !e.target.closest("[data-nav-toggle]")) {
      document.body.classList.remove("nav-open");
    }
  });

  document.querySelectorAll(".msg").forEach(function (m) {
    if (m.classList.contains("success")) setTimeout(function () { m.remove(); }, 5000);
  });

  /* kanban */
  var board = document.querySelector("[data-move-url]");
  if (board) {
    var csrf = (document.querySelector('meta[name="csrf"]') || {}).content || "";
    var urlTemplate = board.getAttribute("data-move-url");

    function updateCounts() {
      document.querySelectorAll(".kcol").forEach(function (col) {
        var n = col.querySelectorAll(".kcard").length;
        var el = col.querySelector("[data-count]");
        if (el) el.textContent = n;
      });
    }

    document.querySelectorAll(".kcard").forEach(function (card) {
      card.addEventListener("dragstart", function (e) {
        e.dataTransfer.setData("text/plain", card.dataset.id);
        e.dataTransfer.effectAllowed = "move";
        card.classList.add("dragging");
      });
      card.addEventListener("dragend", function () { card.classList.remove("dragging"); });
    });

    document.querySelectorAll(".kcol-body").forEach(function (body) {
      body.addEventListener("dragover", function (e) { e.preventDefault(); body.classList.add("over"); });
      body.addEventListener("dragleave", function () { body.classList.remove("over"); });
      body.addEventListener("drop", function (e) {
        e.preventDefault();
        body.classList.remove("over");
        var id = e.dataTransfer.getData("text/plain");
        var card = document.querySelector('.kcard[data-id="' + id + '"]');
        if (!card || card.parentNode === body) return;
        var origin = card.parentNode;
        body.prepend(card);
        updateCounts();
        var data = new FormData();
        data.append("value", body.dataset.value);
        fetch(urlTemplate.replace("__ID__", id), {
          method: "POST", body: data, headers: { "X-CSRFToken": csrf }, credentials: "same-origin"
        }).then(function (r) { return r.json(); }).then(function (res) {
          if (!res.ok) throw new Error(res.error || "Move failed");
        }).catch(function (err) {
          origin.prepend(card);
          updateCounts();
          alert(err.message);
        });
      });
    });
  }

  /* inline formset: add a blank row */
  var addBtn = document.querySelector("[data-add-row]");
  if (addBtn) {
    addBtn.addEventListener("click", function () {
      var prefix = addBtn.getAttribute("data-prefix");
      var total = document.getElementById("id_" + prefix + "-TOTAL_FORMS");
      var tpl = document.getElementById("empty-row");
      var index = parseInt(total.value, 10);
      var holder = document.createElement("tbody");
      holder.innerHTML = tpl.innerHTML.replace(/__prefix__/g, index);
      document.getElementById("rows").appendChild(holder.firstElementChild);
      total.value = index + 1;
    });
  }
})();
