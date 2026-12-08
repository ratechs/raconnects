
/* =========================================================
   R&A CRM APP.JS
   Theme toggle, mobile nav, kanban drag & drop,
   inline formset rows. No dependencies.
   ========================================================= */

(function () {
    "use strict";

    var root = document.documentElement;


    /* =====================================================
       THEME TOGGLE
       ===================================================== */

    function setTheme(theme) {
        root.setAttribute("data-theme", theme);

        try {
            localStorage.setItem("crm-theme", theme);
        } catch (e) {
            // Storage may be blocked.
        }
    }

    document.querySelectorAll("[data-theme-toggle]").forEach(function (btn) {
        btn.addEventListener("click", function () {
            setTheme(
                root.getAttribute("data-theme") === "dark"
                    ? "light"
                    : "dark"
            );
        });
    });


    /* =====================================================
       MOBILE NAVIGATION
       ===================================================== */

    var burger = document.querySelector("[data-nav-toggle]");

    if (burger) {
        burger.addEventListener("click", function () {
            document.body.classList.toggle("nav-open");
        });
    }

    document.addEventListener("click", function (e) {
        if (
            document.body.classList.contains("nav-open") &&
            !e.target.closest(".sidebar") &&
            !e.target.closest("[data-nav-toggle]")
        ) {
            document.body.classList.remove("nav-open");
        }
    });


    /* =====================================================
       MESSAGE DISMISSAL
       ===================================================== */

    document.querySelectorAll(".msg").forEach(function (message) {
        if (message.classList.contains("success")) {
            setTimeout(function () {
                message.remove();
            }, 5000);
        }
    });


    /* =====================================================
       CSRF TOKEN HELPER
       ===================================================== */

    function getCSRFToken() {

        // First: Read token from base.html meta tag.
        var meta = document.querySelector('meta[name="csrf"]');

        var metaToken = meta
            ? meta.getAttribute("content")
            : "";

        // Validate masked Django CSRF token.
        if (
            metaToken &&
            metaToken !== "NOTPROVIDED" &&
            /^[a-zA-Z0-9]{64}$/.test(metaToken)
        ) {
            return metaToken;
        }

        // Second: Try Django CSRF cookie.
        var cookies = document.cookie
            ? document.cookie.split(";")
            : [];

        for (var i = 0; i < cookies.length; i++) {

            var cookie = cookies[i].trim();

            if (cookie.indexOf("csrftoken=") === 0) {

                var cookieToken = decodeURIComponent(
                    cookie.substring("csrftoken=".length)
                );

                if (/^[a-zA-Z0-9]{64}$/.test(cookieToken)) {
                    return cookieToken;
                }
            }
        }

        return null;
    }


    /* =====================================================
       KANBAN DRAG AND DROP
       ===================================================== */

    var board = document.querySelector("[data-move-url]");

    if (board) {

        var urlTemplate = board.getAttribute("data-move-url");

        var draggedCard = null;
        var originalColumn = null;
        var originalNextSibling = null;
        var isMoving = false;


        /* ---------------------------------------------
           UPDATE COLUMN COUNTS
           IMPORTANT:
           Do not count visible cards.
           Django loads only a maximum of 50 cards.
           Use incremental count updates instead.
           --------------------------------------------- */

        function changeCount(columnBody, amount) {

            if (!columnBody) return;

            var column = columnBody.closest(".kcol");

            if (!column) return;

            var countElement = column.querySelector("[data-count]");

            if (!countElement) return;

            var currentCount = parseInt(
                countElement.textContent,
                10
            ) || 0;

            countElement.textContent = Math.max(
                0,
                currentCount + amount
            );
        }


        /* ---------------------------------------------
           HANDLE SERVER RESPONSE
           --------------------------------------------- */

        async function parseResponse(response) {

            var responseText = await response.text();

            var data;

            try {
                data = JSON.parse(responseText);

            } catch (error) {

                console.error(
                    "CRM server returned a non-JSON response:",
                    responseText.substring(0, 1000)
                );

                if (response.status === 403) {
                    throw new Error(
                        "CSRF validation failed. Refresh the page and try again."
                    );
                }

                throw new Error(
                    "The server returned an invalid response. HTTP " +
                    response.status
                );
            }

            if (!response.ok || !data.ok) {
                throw new Error(
                    data.error ||
                    data.message ||
                    "Unable to move this record."
                );
            }

            return data;
        }


        /* ---------------------------------------------
           DRAG START AND DRAG END
           --------------------------------------------- */

        board.querySelectorAll(".kcard").forEach(function (card) {

            card.addEventListener("dragstart", function (e) {

                if (isMoving) {
                    e.preventDefault();
                    return;
                }

                draggedCard = card;
                originalColumn = card.parentNode;
                originalNextSibling = card.nextElementSibling;

                e.dataTransfer.setData(
                    "text/plain",
                    card.dataset.id
                );

                e.dataTransfer.effectAllowed = "move";

                card.classList.add("dragging");
            });


            card.addEventListener("dragend", function () {

                card.classList.remove("dragging");

                board.querySelectorAll(".kcol-body").forEach(
                    function (body) {
                        body.classList.remove("over");
                    }
                );

                draggedCard = null;
                originalColumn = null;
                originalNextSibling = null;
            });

        });


        /* ---------------------------------------------
           COLUMN DRAG EVENTS
           --------------------------------------------- */

        board.querySelectorAll(".kcol-body").forEach(function (body) {

            body.addEventListener("dragover", function (e) {

                if (!draggedCard || isMoving) {
                    return;
                }

                e.preventDefault();

                e.dataTransfer.dropEffect = "move";

                body.classList.add("over");
            });


            body.addEventListener("dragleave", function (e) {

                if (!body.contains(e.relatedTarget)) {
                    body.classList.remove("over");
                }
            });


            /* -----------------------------------------
               DROP
               ----------------------------------------- */

            body.addEventListener("drop", async function (e) {

                e.preventDefault();

                body.classList.remove("over");

                if (!draggedCard || isMoving) {
                    return;
                }

                var card = draggedCard;
                var source = originalColumn;

                if (!source || source === body) {
                    return;
                }

                var recordId = card.dataset.id;
                var newValue = body.dataset.value;

                var csrfToken = getCSRFToken();

                // Never send an invalid CSRF token.
                if (!csrfToken) {

                    alert(
                        "CSRF token is missing or invalid. " +
                        "Refresh the page and try again."
                    );

                    console.error(
                        "CRM CSRF token missing or invalid. " +
                        "Check the meta tag in base.html."
                    );

                    return;
                }

                var moveUrl = urlTemplate.replace(
                    "__ID__",
                    encodeURIComponent(recordId)
                );

                // Preserve original card position.
                var previousNextSibling = originalNextSibling;

                isMoving = true;

                card.classList.add("saving");

                // Optimistically move the card.
                body.prepend(card);

                // Update actual database totals locally.
                // Do not calculate from visible cards.
                changeCount(source, -1);
                changeCount(body, 1);

                try {

                    var response = await fetch(moveUrl, {

                        method: "POST",

                        headers: {
                            "Content-Type": "application/json",
                            "X-CSRFToken": csrfToken,
                            "X-Requested-With": "XMLHttpRequest"
                        },

                        credentials: "same-origin",

                        body: JSON.stringify({
                            value: newValue
                        })

                    });

                    var result = await parseResponse(response);

                    console.log(
                        "Kanban record moved successfully:",
                        result.id,
                        result.value
                    );

                    card.classList.add("move-success");

                    setTimeout(function () {
                        card.classList.remove("move-success");
                    }, 700);

                } catch (error) {

                    console.error(
                        "Kanban move failed:",
                        error
                    );

                    // Restore card to original position.
                    if (
                        previousNextSibling &&
                        previousNextSibling.parentNode === source
                    ) {

                        source.insertBefore(
                            card,
                            previousNextSibling
                        );

                    } else {

                        source.appendChild(card);
                    }

                    // Restore original column counts.
                    changeCount(source, 1);
                    changeCount(body, -1);

                    alert(
                        error.message ||
                        "Unable to move this record."
                    );

                } finally {

                    card.classList.remove("saving");

                    isMoving = false;
                }

            });

        });

    }


    /* =====================================================
       INLINE FORMSET: ADD A BLANK ROW
       ===================================================== */

    var addBtn = document.querySelector("[data-add-row]");

    if (addBtn) {

        addBtn.addEventListener("click", function () {

            var prefix = addBtn.getAttribute("data-prefix");

            var total = document.getElementById(
                "id_" + prefix + "-TOTAL_FORMS"
            );

            var template = document.getElementById("empty-row");

            if (!total || !template) {
                console.error(
                    "Inline formset configuration is missing."
                );
                return;
            }

            var index = parseInt(total.value, 10);

            var holder = document.createElement("tbody");

            holder.innerHTML = template.innerHTML.replace(
                /__prefix__/g,
                index
            );

            var newRow = holder.firstElementChild;

            if (newRow) {

                document.getElementById("rows").appendChild(newRow);

                total.value = index + 1;
            }

        });

    }

})();
