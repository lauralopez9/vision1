(function () {
  const nav = document.querySelector(".nav");
  const navToggle = document.getElementById("navToggle");
  const navLinks = document.querySelectorAll(".nav__link");
  const dropzone = document.getElementById("dropzone");
  const fileInput = document.getElementById("fileInput");
  const previewWrap = document.getElementById("previewWrap");
  const previewImg = document.getElementById("previewImg");
  const previewSparks = document.getElementById("previewSparks");
  const btnDetect = document.getElementById("btnDetect");
  const btnClear = document.getElementById("btnClear");
  const errorMsg = document.getElementById("errorMsg");
  const loading = document.getElementById("loading");
  const resultPlaceholder = document.getElementById("resultPlaceholder");
  const resultWrap = document.getElementById("resultWrap");
  const resultImg = document.getElementById("resultImg");
  const detList = document.getElementById("detList");
  const infoMsg = document.getElementById("infoMsg");
  const footerYear = document.getElementById("footerYear");
  const detTotal = document.getElementById("detTotal");
  const countC0 = document.getElementById("countC0");
  const countC1 = document.getElementById("countC1");
  const countC2 = document.getElementById("countC2");
  const pctC0 = document.getElementById("pctC0");
  const pctC1 = document.getElementById("pctC1");
  const pctC2 = document.getElementById("pctC2");
  const barC0 = document.getElementById("barC0");
  const barC1 = document.getElementById("barC1");
  const barC2 = document.getElementById("barC2");
  const ringC0 = document.getElementById("ringC0");
  const ringC1 = document.getElementById("ringC1");
  const ringC2 = document.getElementById("ringC2");
  const donutTotal = document.getElementById("donutTotal");
  const viewCountBtn = document.getElementById("viewCountBtn");
  const viewPctBtn = document.getElementById("viewPctBtn");
  const statCards = document.querySelectorAll(".det-stat");

  let currentFile = null;
  let lastDetections = [];
  let summaryMode = "count";

  if (footerYear) {
    footerYear.textContent = String(new Date().getFullYear());
  }

  if (nav && navToggle) {
    navToggle.addEventListener("click", function () {
      nav.classList.toggle("nav--open");
      const isOpen = nav.classList.contains("nav--open");
      navToggle.setAttribute("aria-expanded", isOpen ? "true" : "false");
    });

    navLinks.forEach(function (link) {
      link.addEventListener("click", function () {
        nav.classList.remove("nav--open");
        navToggle.setAttribute("aria-expanded", "false");
      });
    });
  }

  if (viewCountBtn && viewPctBtn) {
    viewCountBtn.addEventListener("click", function () {
      setSummaryMode("count");
    });
    viewPctBtn.addEventListener("click", function () {
      setSummaryMode("pct");
    });
  }

  function showError(text) {
    errorMsg.textContent = text;
    errorMsg.hidden = !text;
  }

  function countBySpecies(detections) {
    var counts = { c0: 0, c1: 0, c2: 0 };
    if (!detections || !detections.length) return counts;
    detections.forEach(function (d) {
      var name = String(d["class"] || "").toLowerCase();
      if (name.indexOf("echinochloa") >= 0) counts.c0 += 1;
      else if (name.indexOf("fimbristylis") >= 0) counts.c1 += 1;
      else if (name.indexOf("cyperus") >= 0) counts.c2 += 1;
    });
    return counts;
  }

  function pulseStats() {
    statCards.forEach(function (card) {
      card.classList.remove("is-updated");
      void card.offsetWidth;
      card.classList.add("is-updated");
    });
  }

  function setRingSegment(el, pct, offsetPct) {
    if (!el) return;
    var radius = 42;
    var circumference = 2 * Math.PI * radius;
    var draw = (pct / 100) * circumference;
    var gap = Math.max(0, circumference - draw);
    el.style.strokeDasharray = draw.toFixed(2) + " " + gap.toFixed(2);
    el.style.strokeDashoffset = ((offsetPct / 100) * circumference * -1).toFixed(2);
  }

  function renderSummary(detections) {
    var c = countBySpecies(detections || []);
    var total = c.c0 + c.c1 + c.c2;
    var p0 = total > 0 ? (c.c0 / total) * 100 : 0;
    var p1 = total > 0 ? (c.c1 / total) * 100 : 0;
    var p2 = total > 0 ? (c.c2 / total) * 100 : 0;

    if (countC0) countC0.textContent = String(c.c0);
    if (countC1) countC1.textContent = String(c.c1);
    if (countC2) countC2.textContent = String(c.c2);
    if (summaryMode === "pct") {
      if (pctC0) pctC0.textContent = p0.toFixed(1) + " % del total";
      if (pctC1) pctC1.textContent = p1.toFixed(1) + " % del total";
      if (pctC2) pctC2.textContent = p2.toFixed(1) + " % del total";
      if (pctC0) pctC0.classList.remove("is-muted");
      if (pctC1) pctC1.classList.remove("is-muted");
      if (pctC2) pctC2.classList.remove("is-muted");
    } else {
      if (pctC0) pctC0.textContent = "Conteo actual: " + c.c0;
      if (pctC1) pctC1.textContent = "Conteo actual: " + c.c1;
      if (pctC2) pctC2.textContent = "Conteo actual: " + c.c2;
      if (pctC0) pctC0.classList.add("is-muted");
      if (pctC1) pctC1.classList.add("is-muted");
      if (pctC2) pctC2.classList.add("is-muted");
    }
    if (barC0) barC0.style.width = p0.toFixed(1) + "%";
    if (barC1) barC1.style.width = p1.toFixed(1) + "%";
    if (barC2) barC2.style.width = p2.toFixed(1) + "%";
    setRingSegment(ringC0, p0, 0);
    setRingSegment(ringC1, p1, p0);
    setRingSegment(ringC2, p2, p0 + p1);
    if (donutTotal) donutTotal.textContent = String(total);
    if (detTotal) detTotal.textContent = "Total de malezas detectadas: " + total;
    pulseStats();
  }

  function setSummaryMode(mode) {
    summaryMode = mode === "pct" ? "pct" : "count";
    if (viewCountBtn) viewCountBtn.classList.toggle("is-active", summaryMode === "count");
    if (viewPctBtn) viewPctBtn.classList.toggle("is-active", summaryMode === "pct");
    renderSummary(lastDetections);
  }

  function clearSparks() {
    if (previewSparks) {
      previewSparks.innerHTML = "";
    }
  }

  function burstSparks() {
    if (!previewSparks) return;
    clearSparks();
    var count = 14;
    for (var i = 0; i < count; i++) {
      var spark = document.createElement("span");
      spark.className = "spark";
      var t = i / count + Math.random() * 0.08;
      var angle = t * Math.PI * 2 + (Math.random() - 0.5) * 0.35;
      var edge = Math.random();
      var xPct;
      var yPct;
      if (edge < 0.25) {
        xPct = Math.random() * 100;
        yPct = Math.random() * 18;
      } else if (edge < 0.5) {
        xPct = Math.random() * 100;
        yPct = 82 + Math.random() * 18;
      } else if (edge < 0.75) {
        xPct = Math.random() * 18;
        yPct = Math.random() * 100;
      } else {
        xPct = 82 + Math.random() * 18;
        yPct = Math.random() * 100;
      }
      var ox = Math.cos(angle) * (4 + Math.random() * 10);
      var oy = Math.sin(angle) * (4 + Math.random() * 10);
      spark.style.left = "calc(" + xPct + "% + " + ox.toFixed(1) + "px)";
      spark.style.top = "calc(" + yPct + "% + " + oy.toFixed(1) + "px)";
      spark.style.animationDelay = (Math.random() * 0.12).toFixed(2) + "s";
      previewSparks.appendChild(spark);
    }
    window.setTimeout(clearSparks, 1000);
  }

  function setLoading(on) {
    var busy = Boolean(on);
    loading.classList.toggle("is-active", busy);
    loading.setAttribute("aria-busy", busy ? "true" : "false");
    btnDetect.classList.toggle("is-loading", busy);
    btnDetect.disabled = busy || !currentFile;
  }

  function clearResults() {
    currentFile = null;
    fileInput.value = "";
    previewWrap.hidden = true;
    previewImg.removeAttribute("src");
    previewImg.classList.remove("is-ready");
    clearSparks();
    resultImg.hidden = true;
    resultImg.removeAttribute("src");
    resultImg.classList.remove("is-visible", "is-pulse");
    if (resultWrap) {
      resultWrap.classList.remove("is-revealed");
    }
    resultPlaceholder.hidden = false;
    detList.innerHTML = "";
    infoMsg.hidden = true;
    infoMsg.textContent = "";
    btnDetect.classList.remove("is-loading");
    btnDetect.disabled = true;
    setLoading(false);
    lastDetections = [];
    renderSummary([]);
    showError("");
  }

  function handleFile(file) {
    if (!file || !file.type.startsWith("image/")) {
      showError("Selecciona un archivo de imagen válido.");
      return;
    }
    showError("");
    currentFile = file;
    previewImg.classList.remove("is-ready");
    clearSparks();
    var url = URL.createObjectURL(file);
    previewImg.onload = function () {
      requestAnimationFrame(function () {
        previewImg.classList.add("is-ready");
        burstSparks();
      });
    };
    previewImg.src = url;
    if (previewImg.complete) {
      previewImg.onload();
    }
    previewWrap.hidden = false;
    btnDetect.disabled = false;
  }

  dropzone.addEventListener("click", function () {
    fileInput.click();
  });

  dropzone.addEventListener("keydown", function (e) {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      fileInput.click();
    }
  });

  fileInput.addEventListener("change", function () {
    var f = fileInput.files && fileInput.files[0];
    if (f) handleFile(f);
  });

  ["dragenter", "dragover"].forEach(function (ev) {
    dropzone.addEventListener(ev, function (e) {
      e.preventDefault();
      dropzone.classList.add("dropzone--active");
    });
  });

  ["dragleave", "drop"].forEach(function (ev) {
    dropzone.addEventListener(ev, function (e) {
      e.preventDefault();
      dropzone.classList.remove("dropzone--active");
    });
  });

  dropzone.addEventListener("drop", function (e) {
    var f = e.dataTransfer.files && e.dataTransfer.files[0];
    if (f) handleFile(f);
  });

  btnClear.addEventListener("click", clearResults);

  btnDetect.addEventListener("click", async function () {
    if (!currentFile) {
      showError("Primero sube una imagen.");
      return;
    }
    showError("");
    if (resultWrap) {
      resultWrap.classList.remove("is-revealed");
    }
    resultImg.classList.remove("is-visible", "is-pulse");
    setLoading(true);
    detList.innerHTML = "";
    infoMsg.hidden = true;

    var fd = new FormData();
    fd.append("image", currentFile, currentFile.name);

    try {
      var res = await fetch("/predict", {
        method: "POST",
        body: fd,
      });
      var data = await res.json();

      if (!data.ok) {
        showError(data.error || "Error en el servidor.");
        return;
      }

      resultPlaceholder.hidden = true;
      resultImg.hidden = false;
      resultImg.classList.remove("is-visible", "is-pulse");
      resultImg.onload = function () {
        requestAnimationFrame(function () {
          resultImg.classList.add("is-visible");
          if (resultWrap) {
            resultWrap.classList.add("is-revealed");
          }
          window.setTimeout(function () {
            resultImg.classList.add("is-pulse");
          }, 120);
        });
      };
      resultImg.src = "data:" + (data.image_mime || "image/jpeg") + ";base64," + data.image_base64;
      if (resultImg.complete) {
        resultImg.onload();
      }

      if (data.message) {
        infoMsg.textContent = data.message;
        infoMsg.hidden = false;
      }

      if (data.detections && data.detections.length) {
        lastDetections = data.detections.slice();
        renderSummary(data.detections);
        data.detections.forEach(function (d, index) {
          var li = document.createElement("li");
          li.className = "det-list__item--enter";
          li.style.setProperty("--stagger", String(index));
          var spCls = document.createElement("span");
          spCls.className = "cls";
          spCls.textContent = d.class;
          var spConf = document.createElement("span");
          spConf.className = "conf";
          spConf.textContent = Number(d.confidence).toFixed(2) + " %";
          li.appendChild(spCls);
          li.appendChild(spConf);
          detList.appendChild(li);
        });
      } else if (!data.message) {
        lastDetections = [];
        renderSummary([]);
        infoMsg.textContent = "No hay detecciones.";
        infoMsg.hidden = false;
      } else {
        lastDetections = [];
        renderSummary([]);
      }
      if (typeof window.__agriscanRefreshHistory === "function") {
        window.__agriscanRefreshHistory();
      }
    } catch (err) {
      lastDetections = [];
      renderSummary([]);
      showError("No se pudo conectar con el servidor.");
    } finally {
      setLoading(false);
    }
  });

  var historyGrid = document.getElementById("historyGrid");
  var historyEmpty = document.getElementById("historyEmpty");
  var historyStatRuns = document.getElementById("historyStatRuns");
  var historyStatDets = document.getElementById("historyStatDets");
  var historySearch = document.getElementById("historySearch");
  var historyOrder = document.getElementById("historyOrder");
  var historySpecies = document.getElementById("historySpecies");
  var historyRefreshBtn = document.getElementById("historyRefreshBtn");
  var historyClearAllBtn = document.getElementById("historyClearAllBtn");
  var historyModal = document.getElementById("historyModal");
  var historyModalMeta = document.getElementById("historyModalMeta");
  var historyModalImgOrig = document.getElementById("historyModalImgOrig");
  var historyModalImgProc = document.getElementById("historyModalImgProc");
  var historyModalSpecies = document.getElementById("historyModalSpecies");
  var historyModalDets = document.getElementById("historyModalDets");
  var historyModalDeleteBtn = document.getElementById("historyModalDeleteBtn");
  var historyModalCurrentId = null;
  var historySearchTimer = null;

  function formatHistoryDate(iso) {
    try {
      var d = new Date(iso);
      if (isNaN(d.getTime())) return iso;
      return d.toLocaleString("es-CO", {
        dateStyle: "medium",
        timeStyle: "short",
      });
    } catch (e) {
      return iso;
    }
  }

  function closeHistoryModal() {
    if (!historyModal) return;
    historyModal.hidden = true;
    historyModalCurrentId = null;
    document.body.style.overflow = "";
  }

  function openHistoryModal(runId) {
    if (!historyModal) return;
    historyModalCurrentId = runId;
    historyModal.hidden = false;
    document.body.style.overflow = "hidden";
    historyModalMeta.textContent = "Cargando…";
    historyModalImgOrig.removeAttribute("src");
    historyModalImgProc.removeAttribute("src");
    var tb = historyModalSpecies && historyModalSpecies.querySelector("tbody");
    if (tb) tb.innerHTML = "";
    if (historyModalDets) historyModalDets.innerHTML = "";

    fetch("/api/history/" + encodeURIComponent(runId))
      .then(function (r) {
        return r.json();
      })
      .then(function (data) {
        if (!data.ok || !data.item) {
          historyModalMeta.textContent = data.error || "No se pudo cargar el registro.";
          return;
        }
        var it = data.item;
        var lines = [
          "Fecha: " + formatHistoryDate(it.created_at),
          "Archivo: " + it.original_filename,
          "Modelo: " + it.model_name,
          "Total detecciones: " + it.total_detections,
        ];
        if (it.message) lines.push("Nota: " + it.message);
        historyModalMeta.innerHTML = lines.map(escapeHtml).join("<br />");

        historyModalImgOrig.src = it.original_image_url;
        historyModalImgProc.src = it.processed_image_url;

        if (tb) {
          if (it.species_summary && it.species_summary.length) {
            it.species_summary.forEach(function (s) {
              var tr = document.createElement("tr");
              var td1 = document.createElement("td");
              td1.textContent = s.species;
              var td2 = document.createElement("td");
              td2.textContent = String(s.count);
              var td3 = document.createElement("td");
              td3.textContent = Number(s.avg_confidence_pct).toFixed(2) + " %";
              tr.appendChild(td1);
              tr.appendChild(td2);
              tr.appendChild(td3);
              tb.appendChild(tr);
            });
          } else {
            var tr0 = document.createElement("tr");
            var td0 = document.createElement("td");
            td0.colSpan = 3;
            td0.textContent = "Sin detecciones en este análisis.";
            tr0.appendChild(td0);
            tb.appendChild(tr0);
          }
        }

        if (historyModalDets && it.detections && it.detections.length) {
          it.detections.forEach(function (d) {
            var li = document.createElement("li");
            var sp1 = document.createElement("span");
            sp1.textContent = d.class;
            var sp2 = document.createElement("span");
            sp2.textContent = Number(d.confidence).toFixed(2) + " %";
            li.appendChild(sp1);
            li.appendChild(sp2);
            historyModalDets.appendChild(li);
          });
        } else if (historyModalDets) {
          var lix = document.createElement("li");
          lix.textContent = "—";
          historyModalDets.appendChild(lix);
        }
      })
      .catch(function () {
        historyModalMeta.textContent = "Error de red al cargar el detalle.";
      });
  }

  function escapeHtml(s) {
    var d = document.createElement("div");
    d.textContent = s;
    return d.innerHTML;
  }

  function renderHistoryItems(items) {
    if (!historyGrid) return;
    historyGrid.innerHTML = "";
    if (!items || !items.length) {
      if (historyEmpty) historyEmpty.hidden = false;
      return;
    }
    if (historyEmpty) historyEmpty.hidden = true;
    items.forEach(function (it) {
      var card = document.createElement("article");
      card.className = "history-card";
      card.setAttribute("role", "listitem");

      var thumbs = document.createElement("div");
      thumbs.className = "history-card__thumbs";
      var imgA = document.createElement("img");
      imgA.src = it.thumb_original_url;
      imgA.alt = "";
      var imgB = document.createElement("img");
      imgB.src = it.thumb_processed_url;
      imgB.alt = "";
      thumbs.appendChild(imgA);
      thumbs.appendChild(imgB);

      var body = document.createElement("div");
      body.className = "history-card__body";
      var dt = document.createElement("div");
      dt.className = "history-card__date";
      dt.textContent = formatHistoryDate(it.created_at);
      var fn = document.createElement("div");
      fn.className = "history-card__file";
      fn.textContent = it.original_filename;
      var prev = document.createElement("div");
      prev.className = "history-card__preview";
      prev.textContent = it.species_preview || "";

      var foot = document.createElement("div");
      foot.className = "history-card__footer";
      var badge = document.createElement("span");
      badge.className = "history-card__badge";
      badge.textContent = it.total_detections + " det.";
      var actions = document.createElement("div");
      actions.className = "history-card__actions";
      var btnDet = document.createElement("button");
      btnDet.type = "button";
      btnDet.className = "history-card__btn";
      btnDet.innerHTML = '<i class="fa-solid fa-eye"></i> Ver';
      btnDet.addEventListener("click", function () {
        openHistoryModal(it.id);
      });
      var btnDel = document.createElement("button");
      btnDel.type = "button";
      btnDel.className = "history-card__btn history-card__btn--danger";
      btnDel.innerHTML = '<i class="fa-solid fa-trash"></i>';
      btnDel.setAttribute("aria-label", "Eliminar registro");
      btnDel.addEventListener("click", function () {
        if (!confirm("¿Eliminar este análisis del historial?")) return;
        fetch("/api/history/" + encodeURIComponent(it.id), { method: "DELETE" })
          .then(function (r) {
            return r.json();
          })
          .then(function (data) {
            if (data.ok) {
              if (historyModalCurrentId === it.id) closeHistoryModal();
              refreshHistoryPanel();
            } else {
              alert(data.error || "No se pudo eliminar.");
            }
          })
          .catch(function () {
            alert("Error de red.");
          });
      });
      actions.appendChild(btnDet);
      actions.appendChild(btnDel);
      foot.appendChild(badge);
      foot.appendChild(actions);

      body.appendChild(dt);
      body.appendChild(fn);
      body.appendChild(prev);
      body.appendChild(foot);

      card.appendChild(thumbs);
      card.appendChild(body);
      historyGrid.appendChild(card);
    });
  }

  function loadHistorySpeciesOptions() {
    if (!historySpecies) return;
    var keep = historySpecies.value;
    fetch("/api/history/species")
      .then(function (r) {
        return r.json();
      })
      .then(function (data) {
        if (!data.ok || !Array.isArray(data.species)) return;
        historySpecies.innerHTML = '<option value="">Todas las especies</option>';
        data.species.forEach(function (s) {
          var opt = document.createElement("option");
          opt.value = s.species;
          opt.textContent = s.species + " (" + s.detection_count + ")";
          historySpecies.appendChild(opt);
        });
        if (keep) {
          var ok = false;
          for (var i = 0; i < historySpecies.options.length; i++) {
            if (historySpecies.options[i].value === keep) {
              ok = true;
              break;
            }
          }
          historySpecies.value = ok ? keep : "";
        }
      })
      .catch(function () {});
  }

  function refreshHistoryPanel() {
    if (!historyGrid) return;
    var q = historySearch && historySearch.value ? historySearch.value.trim() : "";
    var order = historyOrder && historyOrder.value === "asc" ? "asc" : "desc";
    var species = historySpecies && historySpecies.value ? historySpecies.value.trim() : "";
    var url = "/api/history?limit=60&order=" + encodeURIComponent(order);
    if (q) url += "&q=" + encodeURIComponent(q);
    if (species) url += "&species=" + encodeURIComponent(species);

    fetch("/api/history/stats")
      .then(function (r) {
        return r.json();
      })
      .then(function (s) {
        if (s.ok && historyStatRuns) historyStatRuns.textContent = String(s.total_runs);
        if (s.ok && historyStatDets) historyStatDets.textContent = String(s.total_detections_all_time);
      })
      .catch(function () {});

    fetch(url)
      .then(function (r) {
        return r.json();
      })
      .then(function (data) {
        if (data.ok) renderHistoryItems(data.items || []);
        else renderHistoryItems([]);
        loadHistorySpeciesOptions();
      })
      .catch(function () {
        renderHistoryItems([]);
        loadHistorySpeciesOptions();
      });
  }

  window.__agriscanRefreshHistory = refreshHistoryPanel;

  if (historyGrid) {
    if (historyRefreshBtn) {
      historyRefreshBtn.addEventListener("click", refreshHistoryPanel);
    }
    if (historyOrder) {
      historyOrder.addEventListener("change", refreshHistoryPanel);
    }
    if (historySpecies) {
      historySpecies.addEventListener("change", refreshHistoryPanel);
    }
    if (historySearch) {
      historySearch.addEventListener("input", function () {
        if (historySearchTimer) window.clearTimeout(historySearchTimer);
        historySearchTimer = window.setTimeout(refreshHistoryPanel, 320);
      });
    }
    if (historyClearAllBtn) {
      historyClearAllBtn.addEventListener("click", function () {
        if (
          !confirm(
            "Se borrarán todos los análisis guardados y las imágenes asociadas. ¿Continuar?"
          )
        ) {
          return;
        }
        fetch("/api/history", { method: "DELETE" })
          .then(function (r) {
            return r.json();
          })
          .then(function (data) {
            if (data.ok) {
              closeHistoryModal();
              refreshHistoryPanel();
            } else {
              alert(data.error || "No se pudo limpiar.");
            }
          })
          .catch(function () {
            alert("Error de red.");
          });
      });
    }

    if (historyModal) {
      historyModal.querySelectorAll("[data-history-modal-close]").forEach(function (el) {
        el.addEventListener("click", closeHistoryModal);
      });
      document.addEventListener("keydown", function (e) {
        if (e.key === "Escape" && historyModal && !historyModal.hidden) closeHistoryModal();
      });
    }

    if (historyModalDeleteBtn) {
      historyModalDeleteBtn.addEventListener("click", function () {
        var id = historyModalCurrentId;
        if (!id) return;
        if (!confirm("¿Eliminar este registro del historial?")) return;
        fetch("/api/history/" + encodeURIComponent(id), { method: "DELETE" })
          .then(function (r) {
            return r.json();
          })
          .then(function (data) {
            if (data.ok) {
              closeHistoryModal();
              refreshHistoryPanel();
            } else {
              alert(data.error || "No se pudo eliminar.");
            }
          })
          .catch(function () {
            alert("Error de red.");
          });
      });
    }

    refreshHistoryPanel();
  }
})();
