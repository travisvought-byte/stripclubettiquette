(function () {
  "use strict";

  // Quick exit: leave for a neutral site and keep this page out of the back button.
  document.querySelectorAll("[data-exit]").forEach(function (a) {
    a.addEventListener("click", function (ev) {
      ev.preventDefault();
      try { sessionStorage.clear(); } catch (err) { /* storage blocked */ }
      window.location.replace(a.href);
    });
  });

  // Collapsible menu on small screens. Without JavaScript the menu stays open.
  var btn = document.querySelector(".navtoggle");
  var nav = document.getElementById("site-nav");
  if (btn && nav) {
    btn.hidden = false;
    nav.classList.add("collapsible");
    btn.addEventListener("click", function () {
      var open = btn.getAttribute("aria-expanded") === "true";
      btn.setAttribute("aria-expanded", String(!open));
      nav.classList.toggle("open", !open);
    });
  }

  // Directory filters. The full table shows without JavaScript.
  var form = document.getElementById("filters");
  if (form) {
    var rows = Array.prototype.slice.call(document.querySelectorAll("#clubs tbody tr"));
    var out = document.getElementById("shown");
    var timer;
    var run = function () {
      var st = form.elements.state.value;
      var status = form.elements.status.value;
      var q = form.elements.q.value.trim().toLowerCase();
      var n = 0;
      rows.forEach(function (r) {
        var ok = (!st || r.dataset.state === st) &&
                 (!status || r.dataset.status === status) &&
                 (!q || r.dataset.text.indexOf(q) !== -1);
        r.hidden = !ok;
        if (ok) { n += 1; }
      });
      out.textContent = n === rows.length
        ? "Showing all " + n + " clubs."
        : "Showing " + n + " of " + rows.length + " clubs.";
    };
    form.hidden = false;
    form.addEventListener("change", run);
    form.addEventListener("input", function () { clearTimeout(timer); timer = setTimeout(run, 250); });
    form.addEventListener("submit", function (ev) { ev.preventDefault(); run(); });
  }
  // Records filter. Every record shows without JavaScript; a state named in the
  // address (?state=OH) is picked on load.
  var rform = document.getElementById("recfilter");
  if (rform) {
    var rsel = rform.elements.state;
    var rrows = Array.prototype.slice.call(document.querySelectorAll("[data-group] tbody tr"));
    var rgroups = Array.prototype.slice.call(document.querySelectorAll("[data-group]"));
    var rout = document.getElementById("rshown");
    var rrun = function () {
      var st = rsel.value;
      var n = 0;
      rrows.forEach(function (r) {
        var ok = !st || r.dataset.state === st;
        r.hidden = !ok;
        if (ok) { n += 1; }
      });
      rgroups.forEach(function (g) {
        var shown = g.querySelectorAll("tbody tr:not([hidden])").length;
        g.hidden = shown === 0;
        var c = g.querySelector("[data-count]");
        if (c) { c.textContent = shown + (shown === 1 ? " record" : " records"); }
      });
      var name = st ? rsel.options[rsel.selectedIndex].text : "";
      rout.textContent = st
        ? "Showing " + n + " of " + rrows.length + " records, for clubs in " + name + "."
        : "Showing all " + rrows.length + " records.";
    };
    var sm = /[?&]state=([A-Z]{2})/.exec(window.location.search);
    if (sm && rsel.querySelector('option[value="' + sm[1] + '"]')) { rsel.value = sm[1]; }
    rform.hidden = false;
    rform.addEventListener("change", rrun);
    rform.addEventListener("submit", function (ev) { ev.preventDefault(); rrun(); });
    if (rsel.value) { rrun(); }
  }

  // Stay away list filter. Every place shows without JavaScript.
  var sform = document.getElementById("safilter");
  if (sform) {
    var ssel = sform.elements.state;
    var sitems = Array.prototype.slice.call(document.querySelectorAll("[data-sagroup] article[data-state]"));
    var sgroups = Array.prototype.slice.call(document.querySelectorAll("[data-sagroup]"));
    var sout = document.getElementById("sashown");
    var srun = function () {
      var st = ssel.value;
      var n = 0;
      sitems.forEach(function (a) {
        var ok = !st || a.dataset.state === st;
        a.hidden = !ok;
        if (ok) { n += 1; }
      });
      sgroups.forEach(function (g) {
        var shown = g.querySelectorAll("article[data-state]:not([hidden])").length;
        g.hidden = shown === 0;
        var c = g.querySelector("[data-count]");
        if (c) { c.textContent = shown + (shown === 1 ? " place" : " places"); }
      });
      var name = st ? ssel.options[ssel.selectedIndex].text : "";
      sout.textContent = st
        ? "Showing " + n + " of " + sitems.length + " places, in " + name + "."
        : "Showing all " + sitems.length + " places.";
    };
    var ssm = /[?&]state=([A-Z]{2})/.exec(window.location.search);
    if (ssm && ssel.querySelector('option[value="' + ssm[1] + '"]')) { ssel.value = ssm[1]; }
    sform.hidden = false;
    sform.addEventListener("change", srun);
    sform.addEventListener("submit", function (ev) { ev.preventDefault(); srun(); });
    if (ssel.value) { srun(); }
  }

  // Claim form: pick the club named in the address (?club=OH-0001), and, when
  // claims go by email, open the visitor's email app with the details filled in.
  var claim = document.getElementById("claim");
  if (claim) {
    var m = /[?&]club=([A-Z]{2}-\d{4})/.exec(window.location.search);
    if (m && claim.elements.club) { claim.elements.club.value = m[1]; }
    var to = claim.getAttribute("data-mailto");
    if (to) {
      claim.addEventListener("submit", function (ev) {
        if (!claim.checkValidity()) { return; }
        ev.preventDefault();
        var lines = [];
        Array.prototype.forEach.call(claim.elements, function (el) {
          if (!el.name || !el.value) { return; }
          var label = claim.querySelector('label[for="' + el.id + '"]');
          var text = el.tagName === "SELECT" ? el.options[el.selectedIndex].text : el.value;
          lines.push((label ? label.textContent : el.name) + ": " + text);
        });
        window.location.href = "mailto:" + to + "?subject=" + encodeURIComponent("Club listing claim") +
          "&body=" + encodeURIComponent(lines.join("\n"));
      });
    }
  }
  // Read aloud. Nothing plays until the reader presses Listen. It reads the
  // visible text from where the reader is on the page and highlights each
  // sentence as it goes. Training modules that have recorded narration
  // (assets/audio/, made by _build/narrate.py) play that recording; everything
  // else uses the browser's own voice.
  var listen = document.querySelector(".listen");
  var hasSpeech = "speechSynthesis" in window && !!window.SpeechSynthesisUtterance;
  var pageName = location.pathname.split("/").pop() || "index.html";
  if (!/\.html$/.test(pageName)) { pageName += ".html"; }
  var mayHaveAudio = typeof window.Audio === "function" && !!window.fetch && /^dancer-training-/.test(pageName);
  if (listen && (hasSpeech || mayHaveAudio)) {
    var synth = hasSpeech ? window.speechSynthesis : null;
    var playBtn = listen.querySelector("[data-listen-play]");
    var stopBtn = listen.querySelector("[data-listen-stop]");
    var prevBtn = listen.querySelector("[data-listen-prev]");
    var nextBtn = listen.querySelector("[data-listen-next]");
    var rateSel = listen.querySelector("[data-listen-rate]");
    // The icon sheet's address, version tag included, as the page wrote it.
    var icons = (playBtn.querySelector("use").getAttribute("href") || "assets/icons.svg").split("#")[0];
    var main = document.getElementById("main");
    var BLOCKS = "h1,h2,h3,h4,h5,p,li,dt,dd,figcaption,td,th,caption,blockquote";
    var SKIP = "script,style,svg,nav,button,select,noscript,.listen,.sr,.mark-done,[hidden],[aria-hidden='true']";
    var canMark = window.CSS && CSS.highlights && window.Highlight;
    var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var list = null, at = 0, run = 0, state = "stopped", marked = null;
    // stopAt: where reading pauses (the end of the page, or of one section).
    // heads[n] is the heading that starts section n; each sentence has its section number.
    var stopAt = 0, heads = [];
    var manifest = null, tracks = {}, audio = null, track = null, waiting = null, pauseTimer = null, spoken = null;
    try { var saved = localStorage.getItem("listen-rate"); if (saved) { rateSel.value = saved; } } catch (err) { /* storage blocked */ }
    var rate = function () { return parseFloat(rateSel.value) || 1; };
    var keyOf = function (t) { return t.toLowerCase().replace(/[^a-z0-9]/g, "").slice(0, 32); };

    var collect = function () {
      var out = [];
      var walker = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
      var group = null, sec = null, secNo = 0, curH2 = null;
      heads = [null];
      var flush = function () {
        if (!group) { return; }
        var text = group.text;
        var re = /[^.!?]+(?:[.!?]+["'”’)]*|$)/g, m;
        while ((m = re.exec(text))) {
          if (!m[0]) { re.lastIndex += 1; continue; }
          var s = m.index + (m[0].length - m[0].replace(/^\s+/, "").length);
          var t = text.slice(s, m.index + m[0].length).trim();
          if (!/[A-Za-z0-9]/.test(t)) { continue; }
          var r = document.createRange();
          var a = locate(group.map, s), b = locate(group.map, s + t.length);
          r.setStart(a.node, a.off); r.setEnd(b.node, b.off);
          out.push({ text: t, range: r, el: group.el, sec: group.sec, n: group.n });
        }
        group = null;
      };
      var locate = function (map, pos) {
        for (var i = map.length - 1; i >= 0; i -= 1) {
          if (pos >= map[i].start) { return { node: map[i].node, off: Math.min(pos - map[i].start, map[i].node.length) }; }
        }
        return { node: map[0].node, off: 0 };
      };
      var n;
      while ((n = walker.nextNode())) {
        var p = n.parentElement;
        if (!p) { continue; }
        if (p.closest(SKIP)) { continue; }
        var h2 = p.closest("h2");
        if (h2 && h2 !== curH2) { curH2 = h2; secNo += 1; heads[secNo] = h2; sec = h2.id || null; }
        var d = p.closest("details");
        if (d && (!d.open || p.closest("summary"))) { continue; }
        var el = p.closest(BLOCKS) || main;
        if (group && group.el !== el) { flush(); }
        if (!group) { group = { el: el, text: "", map: [], sec: sec, n: secNo }; }
        group.map.push({ node: n, start: group.text.length });
        group.text += n.data;
      }
      flush();
      return out;
    };
    // Match each recorded sentence to a sentence on the page, so the page can
    // highlight along. A recording that no longer matches the page is not used.
    var buildTracks = function () {
      tracks = {};
      if (!manifest) { return; }
      var secs = manifest.pages[pageName];
      Object.keys(secs).forEach(function (sec) {
        var f = manifest.files[secs[sec]];
        if (!f || !f.keys || !f.starts) { return; }
        var idx = [];
        list.forEach(function (it, i) { if (it.sec === sec) { idx.push(i); } });
        if (!idx.length) { return; }
        var map = [], p = 0, hits = 0;
        f.keys.forEach(function (k) {
          var found = -1;
          for (var q = p; q < idx.length && q < p + 8; q += 1) { if (keyOf(list[idx[q]].text) === k) { found = q; break; } }
          if (found === -1) { map.push(null); } else { map.push(idx[found]); p = found + 1; hits += 1; }
        });
        if (hits < 0.8 * Math.max(f.keys.length, idx.length)) { return; }
        tracks[sec] = { src: "assets/audio/" + secs[sec] + ".mp3", starts: f.starts, map: map, last: idx[idx.length - 1] };
      });
    };
    var unmark = function () {
      if (canMark) { CSS.highlights.delete("listen"); }
      if (marked) { marked.classList.remove("reading"); marked = null; }
    };
    var mark = function (item) {
      unmark();
      if (canMark) { CSS.highlights.set("listen", new Highlight(item.range)); }
      else { marked = item.el; marked.classList.add("reading"); }
      var box = item.range.getBoundingClientRect();
      if (box.top < 0 || box.bottom > window.innerHeight) {
        item.el.scrollIntoView({ block: "center", behavior: reduce ? "auto" : "smooth" });
      }
    };
    var voice = function () {
      var voices = synth.getVoices().filter(function (v) { return /^en(-|_|$)/i.test(v.lang); });
      var pick = ["Natural", "Samantha", "Google US English", "Aria", "Jenny"];
      for (var i = 0; i < pick.length; i += 1) {
        for (var j = 0; j < voices.length; j += 1) { if (voices[j].name.indexOf(pick[i]) !== -1) { return voices[j]; } }
      }
      return voices[0] || null;
    };
    var setButton = function (playing) {
      playBtn.classList.toggle("playing", playing);
      playBtn.querySelector("span").textContent = playing ? "Pause" : (state === "paused" ? "Resume" : "Listen");
      playBtn.querySelector("use").setAttribute("href", icons + "#" + (playing ? "pause" : "speaker"));
      stopBtn.hidden = prevBtn.hidden = nextBtn.hidden = state === "stopped";
    };
    // Plays from sentence `at`: the recording where this part has one, else the browser's voice.
    var play = function () {
      while (at < stopAt) {
        var t = tracks[list[at].sec];
        if (t) { playTrack(t); return; }
        if (synth) { speak(); return; }
        at += 1;
      }
      if (at < list.length) { endSection(); } else { stop(); }
    };
    // After one section, wait at the start of the next; Resume reads on from there.
    var endSection = function () {
      run += 1; halt(); track = null; state = "paused"; stopAt = list.length;
      unmark(); setButton(false);
    };
    var sectionStart = function (n) {
      for (var i = 0; i < list.length; i += 1) { if (list[i].n >= n) { return i; } }
      return list.length;
    };
    // Starts reading at sentence i: to the end of the page, or only to the end of its section.
    var readFrom = function (i, oneSection) {
      ensureAudio();
      run += 1; halt(); track = null;
      at = i;
      stopAt = oneSection ? sectionStart(list[i].n + 1) : list.length;
      state = "playing"; setButton(true); play();
    };
    var jump = function (dir) {
      if (!list || !list.length) { return; }
      var n = list[Math.min(at, list.length - 1)].n;
      var start = sectionStart(n);
      var target = dir > 0 ? sectionStart(n + 1) : (at > start + 1 ? start : sectionStart(Math.max(n - 1, 0)));
      if (target >= list.length) { stop(); return; }
      readFrom(target, stopAt < list.length);
    };
    // About a second of silence after a heading before the text under it, and a short beat between sections,
    // so the reading doesn't run on. Used by the browser's voice and by the recordings.
    var gapAfter = function (item, next) {
      if (/^H[1-5]$/.test(item.el.tagName)) { return /^H[12]$/.test(item.el.tagName) ? 1000 : 800; }
      return next && next.n !== item.n ? 500 : 0;
    };
    var speak = function () {
      var token = run;
      var item = list[at];
      var u = new SpeechSynthesisUtterance(item.text);
      var v = voice();
      if (v) { u.voice = v; u.lang = v.lang; } else { u.lang = "en-US"; }
      u.rate = rate();
      u.onstart = function () { if (token === run) { mark(item); } };
      u.onend = function () {
        if (token !== run || state !== "playing") { return; }
        at += 1;
        var gap = gapAfter(item, list[at]);
        if (!gap) { play(); return; }
        pauseTimer = setTimeout(function () { if (token === run && state === "playing") { play(); } }, gap / rate());
      };
      u.onerror = function () { if (token === run && state === "playing") { at += 1; play(); } };
      spoken = u; // keeps the utterance alive so its end event fires in every browser
      synth.speak(u);
    };
    var playTrack = function (t) {
      var j0 = -1;
      for (var j = 0; j < t.map.length; j += 1) { if (t.map[j] !== null && t.map[j] >= at) { j0 = j; break; } }
      if (j0 === -1) { at = t.last + 1; play(); return; }
      track = t;
      at = t.map[j0];
      mark(list[at]);
      var token = run;
      var seek = function () {
        if (token !== run) { return; }
        try { audio.currentTime = t.starts[j0] || 0; } catch (err) { /* not seekable yet */ }
      };
      if (audio.getAttribute("src") !== t.src) {
        audio.setAttribute("src", t.src);
        waiting = seek;
      } else { seek(); }
      // play() is called straight away, inside the press, so phones allow it.
      audio.playbackRate = rate();
      var pr = audio.play();
      if (pr && pr.catch) { pr.catch(function () { if (token === run) { failTrack(); } }); }
    };
    var failTrack = function () {
      if (!track) { return; }
      delete tracks[list[at].sec];
      track = null;
      if (state === "playing") { play(); }
    };
    var ensureAudio = function () {
      if (audio || !mayHaveAudio) { return; }
      audio = new Audio();
      audio.preload = "auto";
      audio.addEventListener("loadedmetadata", function () { var w = waiting; waiting = null; if (w) { w(); } });
      audio.addEventListener("timeupdate", function () {
        if (!track || state !== "playing") { return; }
        var now = audio.currentTime + 0.05, j = 0;
        while (j + 1 < track.starts.length && track.starts[j + 1] <= now) { j += 1; }
        while (j > 0 && track.map[j] === null) { j -= 1; }
        var d = track.map[j];
        if (d !== null && d >= stopAt) { at = stopAt; endSection(); return; }
        if (d !== null && d !== at) {
          var gap = d > at ? gapAfter(list[at], list[d]) : 0;
          at = d; mark(list[d]);
          if (gap) {
            // Hold at the start of the next sentence for the pause after a heading, then carry on.
            var token = run, t = track;
            audio.pause();
            try { audio.currentTime = t.starts[j]; } catch (err) { /* keep the current spot */ }
            pauseTimer = setTimeout(function () {
              if (token !== run || state !== "playing" || track !== t) { return; }
              var pr = audio.play();
              if (pr && pr.catch) { pr.catch(function () { if (token === run) { failTrack(); } }); }
            }, gap / rate());
          }
        }
      });
      audio.addEventListener("ended", function () {
        if (!track || state !== "playing") { return; }
        at = track.last + 1; track = null;
        var token = run;
        pauseTimer = setTimeout(function () { if (token === run && state === "playing") { play(); } }, 500 / rate());
      });
      audio.addEventListener("error", function () { if (state === "playing") { failTrack(); } });
    };
    var loadManifest = function () {
      if (!mayHaveAudio || manifest !== null) { return; }
      manifest = false;
      window.fetch("assets/audio/manifest.json").then(function (r) { return r.ok ? r.json() : null; }).then(function (m) {
        if (m && m.pages && m.pages[pageName] && m.files) {
          manifest = m;
          if (list) { buildTracks(); }
          var credit = document.createElement("span");
          credit.className = "listen-credit";
          credit.textContent = "Voice by ElevenLabs";
          listen.appendChild(credit);
        }
      }).catch(function () { /* no recordings; the browser's voice reads it */ });
    };
    var startAt = function () {
      for (var i = 0; i < list.length; i += 1) {
        if (list[i].range.getBoundingClientRect().bottom > 0) { return i; }
      }
      return 0;
    };
    var halt = function () {
      clearTimeout(pauseTimer);
      if (synth) { synth.cancel(); }
      if (audio) { audio.pause(); }
    };
    var stop = function () {
      run += 1; state = "stopped"; at = 0; stopAt = 0; list = null; track = null; waiting = null;
      halt(); unmark(); setButton(false);
    };
    playBtn.addEventListener("click", function () {
      if (state === "playing") {
        run += 1; state = "paused"; halt(); setButton(false); return;
      }
      ensureAudio();
      var resume = state === "paused" && track && audio && audio.getAttribute("src") === track.src && audio.currentTime > 0;
      if (!list) { list = collect(); at = startAt(); stopAt = list.length; buildTracks(); }
      run += 1; state = "playing"; setButton(true);
      if (resume) {
        audio.playbackRate = rate();
        var token = run, pr = audio.play();
        if (pr && pr.catch) { pr.catch(function () { if (token === run) { failTrack(); } }); }
        return;
      }
      halt(); track = null; play();
    });
    stopBtn.addEventListener("click", stop);
    prevBtn.addEventListener("click", function () { jump(-1); });
    nextBtn.addEventListener("click", function () { jump(1); });
    // A "Listen to this section" button under each section heading.
    Array.prototype.forEach.call(main.querySelectorAll("h2"), function (h) {
      if (h.closest(SKIP) || h.closest("details:not([open])") || !/[A-Za-z0-9]/.test(h.textContent)) { return; }
      var wrap = document.createElement("p");
      wrap.className = "sec-listen";
      var b = document.createElement("button");
      b.type = "button";
      b.innerHTML = playBtn.querySelector("svg").outerHTML + "<span>Listen to this section</span>";
      b.querySelector("use").setAttribute("href", icons + "#speaker");
      b.addEventListener("click", function () {
        if (!list) { list = collect(); buildTracks(); }
        var n = heads.indexOf(h);
        if (n < 1) { return; }
        var i = sectionStart(n);
        if (i < list.length && list[i].n === n) { readFrom(i, true); }
      });
      wrap.appendChild(b);
      h.parentNode.insertBefore(wrap, h.nextSibling);
    });
    rateSel.addEventListener("change", function () {
      try { localStorage.setItem("listen-rate", rateSel.value); } catch (err) { /* storage blocked */ }
      if (audio) { audio.playbackRate = rate(); }
      if (state === "playing" && !track && synth) { run += 1; synth.cancel(); speak(); }
    });
    document.addEventListener("keydown", function (ev) { if (ev.key === "Escape" && state !== "stopped") { stop(); } });
    window.addEventListener("pagehide", halt);
    loadManifest();
    listen.hidden = false;
  }

  // Dancer training: show where the reader is in the rail, and let them mark
  // modules done. Progress stays in this browser only.
  var rail = document.querySelector(".rail");
  if (rail) {
    var links = Array.prototype.slice.call(rail.querySelectorAll("a[href^='#']"));
    var heads = links.map(function (a) { return document.getElementById(a.getAttribute("href").slice(1)); });
    var current = function () {
      var idx = 0;
      heads.forEach(function (h, i) { if (h && h.getBoundingClientRect().top < window.innerHeight * 0.3) { idx = i; } });
      links.forEach(function (a, i) {
        if (i === idx) { a.setAttribute("aria-current", "location"); } else { a.removeAttribute("aria-current"); }
      });
    };
    var ticking = false;
    window.addEventListener("scroll", function () {
      if (ticking) { return; }
      ticking = true;
      window.requestAnimationFrame(function () { current(); ticking = false; });
    }, { passive: true });
    current();

    var key = "training-done:" + location.pathname;
    var done = [];
    try { done = JSON.parse(localStorage.getItem(key) || "[]"); } catch (err) { done = []; }
    var buttons = Array.prototype.slice.call(document.querySelectorAll("[data-done]"));
    var count = rail.querySelector(".rail-count");
    var paint = function () {
      buttons.forEach(function (b) {
        var n = b.getAttribute("data-done");
        var on = done.indexOf(n) !== -1;
        b.setAttribute("aria-pressed", String(on));
        b.querySelector("span").textContent = on ? "Module " + n + " done" : "Mark module " + n + " done";
        var li = rail.querySelector("[data-module='" + n + "']");
        if (li) {
          li.classList.toggle("done", on);
          li.querySelector(".done-sr").hidden = !on;
        }
      });
      count.textContent = done.length + " of " + buttons.length + " done";
      count.hidden = false;
    };
    buttons.forEach(function (b) {
      b.parentNode.hidden = false;
      b.addEventListener("click", function () {
        var n = b.getAttribute("data-done");
        var i = done.indexOf(n);
        if (i === -1) { done.push(n); } else { done.splice(i, 1); }
        try { localStorage.setItem(key, JSON.stringify(done)); } catch (err) { /* storage blocked */ }
        paint();
      });
    });
    paint();
  }
})();
