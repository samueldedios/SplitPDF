"use strict";

// --- estado -----------------------------------------------------------------
const estado = {
  token: new URLSearchParams(location.search).get("t") || "",
  entradas: [],
  trabajo: null,
  fuente: null,
  procesando: false,
  tema: localStorage.getItem("tema") || "auto",
};

const $ = (id) => document.getElementById(id);
const formatear = (bytes) => {
  if (bytes < 1024) return bytes + " B";
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(0) + " KB";
  return (bytes / (1024 * 1024)).toFixed(1) + " MB";
};

function aviso(texto) {
  const toast = $("toast");
  toast.textContent = texto;
  toast.hidden = false;
  clearTimeout(aviso._t);
  aviso._t = setTimeout(() => { toast.hidden = true; }, 6000);
}

async function api(ruta, opciones = {}) {
  const cabeceras = Object.assign({ "X-Token": estado.token }, opciones.headers || {});
  const respuesta = await fetch(ruta, Object.assign({}, opciones, { headers: cabeceras }));
  if (!respuesta.ok) {
    let mensaje = "Error " + respuesta.status;
    try { mensaje = (await respuesta.json()).error || mensaje; } catch (_) { /* sin cuerpo */ }
    throw new Error(mensaje);
  }
  const tipo = respuesta.headers.get("Content-Type") || "";
  return tipo.includes("application/json") ? respuesta.json() : respuesta.text();
}

// --- tema -------------------------------------------------------------------
function aplicarTema() {
  const oscuroSistema = matchMedia("(prefers-color-scheme: dark)").matches;
  const oscuro = estado.tema === "oscuro" || (estado.tema === "auto" && oscuroSistema);
  document.documentElement.dataset.tema = oscuro ? "oscuro" : "claro";
  $("tema").setAttribute("aria-label", oscuro ? "Cambiar a tema claro" : "Cambiar a tema oscuro");
}
$("tema").addEventListener("click", () => {
  const actual = document.documentElement.dataset.tema === "oscuro";
  estado.tema = actual ? "claro" : "oscuro";
  localStorage.setItem("tema", estado.tema);
  aplicarTema();
});
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", aplicarTema);
aplicarTema();

// --- lista de archivos ------------------------------------------------------
function pintarLista() {
  const lista = $("lista");
  lista.textContent = "";
  $("vacio").hidden = estado.entradas.length > 0;
  for (const entrada of estado.entradas) {
    const li = document.createElement("li");
    li.className = "elemento";

    const icono = document.createElement("span");
    icono.className = "icono-pdf";
    icono.textContent = "PDF";

    const datos = document.createElement("span");
    datos.className = "datos";
    const nombre = document.createElement("span");
    nombre.className = "nombre";
    nombre.textContent = entrada.nombre;
    const meta = document.createElement("span");
    meta.className = "meta";
    meta.textContent = entrada.subiendo
      ? "Subiendo…"
      : `${entrada.paginas} página${entrada.paginas === 1 ? "" : "s"} · ${formatear(entrada.tamano)}`;
    datos.append(nombre, meta);

    const quitar = document.createElement("button");
    quitar.type = "button";
    quitar.className = "quitar";
    quitar.textContent = "✕";
    quitar.setAttribute("aria-label", "Quitar " + entrada.nombre);
    quitar.disabled = estado.procesando;
    quitar.addEventListener("click", () => eliminar(entrada));

    li.append(icono, datos, quitar);
    lista.append(li);
  }
  actualizarBoton();
}

function actualizarBoton() {
  const listos = estado.entradas.filter((e) => !e.subiendo).length;
  $("procesar").disabled = estado.procesando || listos === 0;
  if (!estado.procesando) {
    $("estado").textContent = listos === 0
      ? "Añade un PDF para empezar."
      : `${listos} PDF listo${listos === 1 ? "" : "s"} para separar.`;
  }
}

async function eliminar(entrada) {
  if (estado.procesando) return;
  try {
    await api("/api/entrada/" + entrada.id, { method: "DELETE" });
  } catch (e) {
    aviso(e.message);
    return;
  }
  estado.entradas = estado.entradas.filter((e) => e.id !== entrada.id);
  pintarLista();
}

// --- selección y subida -----------------------------------------------------
async function subirArchivos(archivos) {
  const pdfs = [...archivos].filter((f) => f.type === "application/pdf" || /\.pdf$/i.test(f.name));
  if (!pdfs.length) {
    aviso("Elige archivos PDF.");
    return;
  }
  for (const archivo of pdfs) {
    if (archivo.size > 300 * 1024 * 1024) {
      aviso(`${archivo.name} supera los 300 MB.`);
      continue;
    }
    const provisional = { id: null, nombre: archivo.name, subiendo: true, paginas: 0, tamano: archivo.size };
    estado.entradas.push(provisional);
    pintarLista();
    try {
      const respuesta = await fetch("/api/subir", {
        method: "POST",
        headers: {
          "X-Token": estado.token,
          "X-Nombre": encodeURIComponent(archivo.name),
          "Content-Type": "application/pdf",
        },
        body: archivo,
      });
      const datos = await respuesta.json();
      if (!respuesta.ok) throw new Error(datos.error || "No se pudo subir el archivo.");
      Object.assign(provisional, datos, { subiendo: false });
    } catch (e) {
      estado.entradas = estado.entradas.filter((x) => x !== provisional);
      aviso(e.message);
    }
    pintarLista();
  }
}

const zona = $("zona");
const selector = $("archivos");
zona.addEventListener("click", () => selector.click());
zona.addEventListener("keydown", (e) => {
  if (e.key === "Enter" || e.key === " ") { e.preventDefault(); selector.click(); }
});
selector.addEventListener("change", () => { subirArchivos(selector.files); selector.value = ""; });

for (const evento of ["dragenter", "dragover"]) {
  zona.addEventListener(evento, (e) => { e.preventDefault(); zona.classList.add("arrastrando"); });
}
for (const evento of ["dragleave", "drop"]) {
  zona.addEventListener(evento, (e) => { e.preventDefault(); zona.classList.remove("arrastrando"); });
}
zona.addEventListener("drop", (e) => { if (e.dataTransfer) subirArchivos(e.dataTransfer.files); });

// --- opciones ---------------------------------------------------------------
function opcionesActuales() {
  const patron = $("patron").value.trim();
  const linea = $("linea").value.trim();
  return {
    separador: $("separador").value,
    mayusculas: $("mayusculas").value,
    prefijo: $("prefijo").value,
    sufijo: $("sufijo").value,
    paginas: $("paginas").value.trim(),
    sin_acentos: $("sin_acentos").checked,
    verificar: $("verificar").checked,
    patron: patron || null,
    linea: linea ? Number(linea) : null,
  };
}

// --- ejecución --------------------------------------------------------------
function reiniciarPaneles() {
  $("progreso").hidden = false;
  $("resultados").hidden = true;
  $("consola").textContent = "";
  $("cuerpo-tabla").textContent = "";
  $("avisos").hidden = true;
  $("barra").hidden = false;
  $("relleno").style.width = "0%";
  if (estado.fuente) { estado.fuente.close(); estado.fuente = null; }
}

function log(texto) {
  const consola = $("consola");
  consola.textContent += (consola.textContent ? "\n" : "") + texto;
  consola.scrollTop = consola.scrollHeight;
}

function mostrarResultados(resumen) {
  const cuerpo = $("cuerpo-tabla");
  cuerpo.textContent = "";
  resumen.archivos.forEach((fila, indice) => {
    const tr = document.createElement("tr");

    const tdArchivo = document.createElement("td");
    const enlace = document.createElement("a");
    enlace.href = `/api/archivo/${resumen.id}/${indice}?t=${encodeURIComponent(estado.token)}`;
    enlace.textContent = fila.archivo;
    enlace.setAttribute("download", fila.archivo);
    tdArchivo.append(enlace);

    const tdNombre = document.createElement("td");
    tdNombre.textContent = fila.nombre || "—";

    const tdMetodo = document.createElement("td");
    tdMetodo.textContent = fila.metodo || "—";

    const tdAccion = document.createElement("td");
    const descargar = document.createElement("a");
    descargar.href = enlace.href;
    descargar.textContent = "Descargar";
    descargar.setAttribute("download", fila.archivo);
    tdAccion.append(descargar);

    tr.append(tdArchivo, tdNombre, tdMetodo, tdAccion);
    cuerpo.append(tr);
  });

  $("descargar-zip").href = `/api/zip/${resumen.id}?t=${encodeURIComponent(estado.token)}`;
  $("descargar-csv").href = `/api/registro/${resumen.id}?t=${encodeURIComponent(estado.token)}`;
  if (resumen.avisos && resumen.avisos.length) {
    $("avisos").textContent = resumen.avisos.join("\n");
    $("avisos").hidden = false;
  }
  $("resultados").hidden = false;
  $("resultados").scrollIntoView({ behavior: "smooth", block: "start" });
}

$("procesar").addEventListener("click", async () => {
  if (estado.procesando) return;
  estado.procesando = true;
  pintarLista();
  reiniciarPaneles();
  $("estado").textContent = "Procesando…";
  try {
    const ids = estado.entradas.filter((e) => e.id).map((e) => e.id);
    const datos = await api("/api/procesar", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ids, opciones: opcionesActuales() }),
    });
    estado.trabajo = datos.id;
    escuchar(datos.id, datos.paginas);
  } catch (e) {
    aviso(e.message);
    $("estado").textContent = "No se pudo procesar.";
    estado.procesando = false;
    pintarLista();
  }
});

function escuchar(id, paginas) {
  const fuente = new EventSource(`/api/progreso/${id}?t=${encodeURIComponent(estado.token)}`);
  estado.fuente = fuente;
  fuente.onmessage = (evento) => {
    let datos;
    try { datos = JSON.parse(evento.data); } catch (_) { return; }
    if (datos.tipo === "pagina") {
      const total = datos.total || paginas || 1;
      $("relleno").style.width = Math.min(100, (datos.hechas / total) * 100).toFixed(1) + "%";
      $("estado").textContent = `Página ${datos.hechas} de ${total} · ${datos.archivo}`;
    } else if (datos.tipo === "archivo") {
      log(`— ${datos.nombre} (${datos.indice}/${datos.total}) —`);
    } else if (datos.tipo === "log") {
      log(datos.texto);
    } else if (datos.tipo === "estado" && datos.estado === "procesando") {
      $("estado").textContent = "Procesando…";
    } else if (datos.tipo === "fin") {
      terminar();
      $("relleno").style.width = "100%";
      const total = datos.resumen.procesadas;
      $("estado").textContent = `Listo: ${total} PDF generados.`;
      mostrarResultados(datos.resumen);
    } else if (datos.tipo === "error") {
      terminar();
      $("estado").textContent = "Error.";
      aviso(datos.mensaje);
    }
  };
  fuente.onerror = () => {
    if (estado.procesando) {
      // Reintento: EventSource se reconecta solo; si el trabajo terminó, cerramos.
      fetch(`/api/estado/${id}?t=${encodeURIComponent(estado.token)}`)
        .then((r) => r.json())
        .then((res) => {
          if (res.estado === "listo" && !$("resultados").hidden) return;
          if (res.estado === "listo") { terminar(); mostrarResultados(res); $("estado").textContent = "Listo."; }
          if (res.estado === "error") { terminar(); aviso(res.error || "Error."); }
        })
        .catch(() => {});
    }
  };
}

function terminar() {
  estado.procesando = false;
  if (estado.fuente) { estado.fuente.close(); estado.fuente = null; }
  pintarLista();
  $("barra").hidden = false;
}

// --- inicio -----------------------------------------------------------------
(async function iniciar() {
  try {
    const info = await api("/api/version");
    $("version").textContent = info.version;
  } catch (_) {
    $("version").textContent = "";
  }
  pintarLista();
})();
