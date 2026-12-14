/**
-> Gestionara - simulateur.js
-> TaskActive module: net income simulator (bloc_simulateur.html)
-> Copyright (c) Voxeling. All rights reserved.
**/

// The calculation is NOT written here: it comes from engine.js, the TaskActive app's
// engine (src/domain) built with "pnpm build:engine". Site and app give the same result.
// Texts are set with textContent only: nothing typed by a visitor becomes HTML.

(function () {
    "use strict";

    var Engine = window.TaskActiveEngine;
    var ratesRequests = {};

    function pad(number) {
        return String(number).padStart(2, "0");
    }

    // Today in the visitor's time zone, as "YYYY-MM-DD"
    function today() {
        var date = new Date();
        return date.getFullYear() + "-" + pad(date.getMonth() + 1) + "-" + pad(date.getDate());
    }

    function loadRates(url) {
        if (!ratesRequests[url]) {
            ratesRequests[url] = fetch(url, { credentials: "same-origin" }).then(function (response) {
                if (!response.ok) {
                    throw new Error("rates.json: " + response.status);
                }
                return response.json();
            });
        }
        return ratesRequests[url];
    }

    // CFP depends on the status: a liberal profession for BNC, a trader for the sale of goods
    function statusFor(activity, bicStatus) {
        if (activity === "BNC_SSI" || activity === "BNC_CIPAV") {
            return "LIBERAL";
        }
        if (activity === "BIC_VENTE") {
            return "COMMERCANT";
        }
        return bicStatus;
    }

    function readNumber(input, minimum, maximum) {
        var value = Number(String(input.value).replace(",", "."));
        if (!isFinite(value) || value < minimum || value > maximum) {
            return null;
        }
        return value;
    }

    function start(root) {
        if (root.dataset.started) {
            return;
        }
        root.dataset.started = "true";

        var form = root.querySelector("form");
        var result = root.querySelector("[data-resultat]");
        var error = root.querySelector("[data-erreur]");
        var statusRow = root.querySelector("[data-statut]");
        var threshold = root.querySelector("[data-seuil]");
        var ceiling = root.querySelector("[data-plafond]");
        var source = root.querySelector("[data-source]");

        function show(key, text) {
            root.querySelector('[data-valeur="' + key + '"]').textContent = text;
        }

        function fail(message) {
            result.hidden = true;
            error.textContent = message;
            error.hidden = false;
        }

        if (!Engine) {
            fail("Le simulateur est momentanément indisponible.");
            return;
        }

        loadRates(root.dataset.ratesUrl).then(function (rates) {
            function update() {
                var activity = form.elements.activite.value;
                statusRow.hidden = activity !== "BIC_SERVICES";

                var hourly = readNumber(form.elements.taux, 1, 2000);
                var hours = readNumber(form.elements.heures, 1, 80);
                var weeks = readNumber(form.elements.semaines, 1, 52);
                if (hourly === null || hours === null || weeks === null) {
                    fail("Vérifiez les nombres saisis : taux de 1 à 2 000 €, 1 à 80 heures, 1 à 52 semaines.");
                    return;
                }

                var date = today();
                var period = Engine.findRatePeriod(rates.ratePeriods, activity, date);
                var thresholdPeriod = Engine.findThresholdPeriod(rates.thresholdPeriods, date);
                if (!period || !thresholdPeriod) {
                    fail("Les taux de cette activité ne sont pas encore disponibles.");
                    return;
                }

                var profile = {
                    userActivity: activity,
                    userStatus: statusFor(activity, form.elements.statut.value),
                    startDate: "2000-01-01",
                    acre: false,
                    versementLiberatoire: form.elements.versement_liberatoire.checked,
                };
                var hourlyCents = Math.round(hourly * 100);
                var yearly = hourlyCents * hours * weeks;
                var monthly = Engine.computeNet(Math.round(yearly / 12), profile, period, date, 0);
                var perHour = Engine.computeNet(hourlyCents, profile, period, date, 0);

                show("brut", Engine.formatEuros(monthly.gross));
                show("prelevements", "− " + Engine.formatEuros(monthly.total));
                show("net", Engine.formatEuros(monthly.net));
                show("net_horaire", Engine.formatEuros(perHour.net));

                var limits = thresholdPeriod.thresholds[Engine.thresholdCategory(activity)];
                var yearlyText = Engine.formatEuros(yearly);
                var vat = Engine.vatStatus(yearly, limits);
                if (vat === "FRANCHISE") {
                    threshold.textContent = "Avec " + yearlyText + " de chiffre d'affaires par an, vous restez sous le seuil de franchise de TVA (" + Engine.formatEuros(limits.vatBase) + ").";
                } else if (vat === "SEUIL_DEPASSE") {
                    threshold.textContent = "Avec " + yearlyText + " par an, vous dépassez le seuil de franchise de TVA (" + Engine.formatEuros(limits.vatBase) + ") : la TVA s'appliquera au 1er janvier de l'année suivante.";
                } else {
                    threshold.textContent = "Avec " + yearlyText + " par an, vous dépassez le seuil majoré de TVA (" + Engine.formatEuros(limits.vatMajore) + ") : la TVA est due dès le jour du dépassement.";
                }
                ceiling.hidden = yearly <= limits.microCeiling;
                ceiling.textContent = "Ce chiffre d'affaires dépasse le plafond du régime micro (" + Engine.formatEuros(limits.microCeiling) + ").";

                // Only an https:// address becomes a link
                if (typeof period.source === "string" && period.source.indexOf("https://") === 0) {
                    source.href = period.source;
                    source.hidden = false;
                } else {
                    source.hidden = true;
                }

                error.hidden = true;
                result.hidden = false;
            }

            form.addEventListener("input", update);
            form.addEventListener("change", update);
            form.addEventListener("submit", function (event) {
                event.preventDefault();
            });
            update();
        }).catch(function () {
            fail("Les taux n'ont pas pu être chargés. Réessayez plus tard.");
        });
    }

    var blocks = document.querySelectorAll("[data-taskactive-simulateur]");
    for (var index = 0; index < blocks.length; index++) {
        start(blocks[index]);
    }
})();
