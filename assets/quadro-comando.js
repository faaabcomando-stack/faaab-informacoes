(() => {
  "use strict";
  const scriptUrl = document.currentScript.src;
  const assetBase = new URL("comando/", scriptUrl);
  const holdersUrl = new URL("comando/titulares.json", scriptUrl);
  const forces = {
    eb: { name: "do Exército", uniform: "General do Exército · Uniforme 5 A1" },
    fab: { name: "da Aeronáutica", uniform: "Tenente-Brigadeiro do Ar · Uniforme 5 A" },
    mb: { name: "da Marinha", uniform: "Almirante de Esquadra · Uniforme branco 5.5" },
    pm: { name: "da Polícia Militar", uniform: "Uniforme de passeio · 2º A", general: true },
    cbm: { name: "do Corpo de Bombeiros Militar", uniform: "Uniforme de passeio", general: true }
  };
  let registry = null;
  let loaded = false;
  let snapshotUnavailable = false;

  function safeAvatar(url) {
    try {
      const parsed = new URL(url);
      return parsed.protocol === "https:" && (
        parsed.hostname === "rbxcdn.com" || parsed.hostname.endsWith(".rbxcdn.com")
      ) ? parsed.href : null;
    } catch {
      return null;
    }
  }

  function refresh(container, key) {
    if (!container || container.dataset.force !== key) return;
    const holder = registry?.forcas?.[key]?.comandante;
    const caption = container.querySelector(".quadro-ocupante");
    const image = container.querySelector(".quadro-retrato img");
    const figure = container.querySelector(".quadro-retrato");
    if (!caption || !image || !figure) return;
    const extra = container.querySelector(".quadro-nota-avatar");
    const basePhoto = new URL(key + "-farda.webp", assetBase).href;
    const fallback = () => {
      figure.classList.remove("quadro-avatar-real");
      image.onerror = null;
      image.onload = null;
      if (extra) extra.textContent = "Farda ilustrativa · sem renderização do avatar";
      if (image.src !== basePhoto) image.src = basePhoto;
      image.alt = "Farda de referência da FAAAB, sem avatar de titular";
    };
    const verified = holder?.estado === "titular";
    const old = holder?.estado === "consulta_indisponivel" ? holder?.ultimo_confirmado : null;
    const person = verified ? holder : old;
    const signature = JSON.stringify({
      key, estado: holder?.estado, usuario: person?.usuario_id,
      nome: person?.nome_usuario, avatar: person?.avatar_url, loaded, snapshotUnavailable
    });
    // Compare antes de tocar no DOM: evita apagar a legenda e trocar a foto
    // por uma farda de referência a cada nova consulta sem mudanças.
    if (container.dataset.lastHolder === signature) return;
    container.dataset.lastHolder = signature;
    caption.replaceChildren();
    const line = document.createElement("strong");
    const note = document.createElement("small");
    fallback();
    if (person?.usuario_id && Number.isSafeInteger(person.usuario_id) && person.usuario_id > 0) {
      const profile = document.createElement("a");
      profile.href = "https://www.roblox.com/users/" + person.usuario_id + "/profile";
      profile.target = "_blank";
      profile.rel = "noopener noreferrer";
      profile.textContent = person.nome_usuario
        ? "@" + person.nome_usuario : "Roblox #" + person.usuario_id;
      line.append(profile);
      note.textContent = verified && !snapshotUnavailable
        ? "Titular confirmado pelo cargo do grupo"
        : "Último titular confirmado · consulta temporariamente indisponível";
      const avatar = safeAvatar(person.avatar_url);
      if (avatar) {
        image.onload = () => {
          image.onload = null;
          figure.classList.add("quadro-avatar-real");
          image.alt = "Miniatura 2D do avatar de " + (person.nome_usuario || person.usuario_id) +
            " no Roblox; não representa a farda aplicada";
          if (extra) extra.textContent = "Miniatura 2D do Roblox · farda não aplicada";
        };
        image.onerror = () => {
          fallback();
          delete container.dataset.lastHolder;
        };
        if (extra) extra.textContent = "Carregando miniatura 2D do Roblox…";
        image.src = avatar;
      }
    } else {
      const states = {
        vago: "Cargo de comandante vago",
        aguardando_historico: "Aguardando histórico do primeiro comandante",
        ordem_indeterminada: "Ordem de ingresso não confirmada",
        configuracao_pendente: "Cargo do grupo ainda não configurado",
        consulta_indisponivel: "Consulta ao Roblox indisponível"
      };
      line.textContent = holder ? (states[holder.estado] || "Comando em atualização")
        : (loaded ? "Consulta ainda não disponível" : "Verificando titular…");
      note.textContent = "Imagem: farda de referência, sem titular identificado";
    }
    caption.append(line, note);
  }

  function render(container, key) {
    const force = forces[key];
    if (!container || !force) return;
    if (container.dataset.force !== key) {
      delete container.dataset.lastHolder;
      container.dataset.force = key;
      container.innerHTML = '<picture class="quadro-bandeira" aria-hidden="true">' +
        '<source media="(prefers-reduced-motion: no-preference)" srcset="' + assetBase + key + '-animado.webp">' +
        '<img src="' + assetBase + key + '-bandeira.webp" alt="" width="720" height="454"></picture>' +
        '<div class="quadro-titulo"><h2><span>' +
        (force.general ? 'Comandante-Geral' : 'Comandante') +
        '</span> <em>' + force.name + '</em></h2><p>Farda de referência: ' +
        force.uniform + '</p><div class="quadro-ocupante" aria-live="polite"></div></div>' +
        '<div class="quadro-retrato"><img src="' + assetBase + key +
        '-farda.webp" alt="Farda de referência sem titular identificado" width="900" height="1080">' +
        '<small class="quadro-nota-avatar">Farda ilustrativa · sem renderização do avatar</small></div>';
    }
    refresh(container, key);
  }

  window.FAAABQuadroComando = render;
  for (const el of document.querySelectorAll("[data-quadro-comando]")) {
    if (el.dataset.quadroComando) render(el, el.dataset.quadroComando);
  }
  let pending = false;
  function loadSnapshot() {
    if (pending) return;
    pending = true;
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 15000);
    fetch(holdersUrl, { cache: "no-store", signal: controller.signal }).then(r => {
      if (!r.ok) throw new Error("Snapshot indisponível");
      return r.json();
    }).then(data => {
      if (data?.versao !== 1 || !data.forcas || typeof data.forcas !== "object" || Array.isArray(data.forcas)) {
        throw new Error("Snapshot inválido");
      }
      registry = data;
      snapshotUnavailable = false;
    }).catch(() => {
      // Não substituir uma consulta anterior por falha temporária do navegador.
      snapshotUnavailable = true;
      if (!loaded) registry = null;
    }).finally(() => {
      clearTimeout(timeout);
      pending = false;
      loaded = true;
      document.querySelectorAll("[data-quadro-comando]").forEach(el => {
        const key = el.dataset.force || el.dataset.quadroComando;
        refresh(el, key);
      });
    });
  }
  loadSnapshot();
  setInterval(() => {
    if (!document.hidden) loadSnapshot();
  }, 5 * 60 * 1000);
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) loadSnapshot();
  });
})();
