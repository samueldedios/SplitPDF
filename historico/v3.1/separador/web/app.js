"use strict";

// --- estado -----------------------------------------------------------------
const params = new URLSearchParams(location.search);
const MODO = location.pathname.indexOf("/escritorio") === 0 ? "escritorio" : "navegador";

const estado = {
  token: params.get("t") || "",
  entradas: [],
  trabajo: null,
  fuente: null,
  procesando: false,
  tema: localStorage.getItem("tema") || "auto",
  resultado: null,
};

const $ = (id) => document.getElementById(id);
const SALTO = String.fromCharCode(10);

const formatear = (bytes) => {
  if (bytes < 1024) return bytes + " B";
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(0) + " KB";
  return (bytes / (1024 * 1024)).toFixed(1) + " MB";
};

const carpetaCorta = (ruta) => {
  if (!ruta) return "";
  const partes = ruta.replace(/[\\/]+$/, "").split(/[\\/]/);
  return partes.length > 2 ? "…/" + partes.slice(-2).join("/") : ruta;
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
  return respuesta.json();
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
  $("contador").textContent = String(estado.entradas.length);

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
    nombre.title = entrada.ruta || entrada.nombre;
    const meta = document.createElement("span");
    meta.className = "meta";
    if (entrada.subiendo) {
      meta.textContent = "Subiendo…";
    } else {
      const detalle = `${entrada.paginas} pág. · ${formatear(entrada.tamano)}`;
      meta.textContent = entrada.local && entrada.carpeta
        ? `${detalle} · ${carpetaCorta(entrada.carpeta)}`
        : detalle;
    }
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
  pintarDestino();
  actualizarBoton();
}

function pintarDestino() {
  const destino = $("destino");
  const listas = estado.entradas.filter((e) => !e.subiendo);
  if (MODO !== "escritorio" || !listas.length) {
    destino.hidden = true;
    return;
  }
  const carpetas = [...new Set(listas.map((e) => e.carpeta).filter(Boolean))];
  const subcarpeta = !$("misma_carpeta").checked;
  if (carpetas.length === 1) {
    destino.textContent = subcarpeta
      ? `Se guardará en: ${carpetas[0]} · una subcarpeta por PDF`
      : `Se guardará en: ${carpetas[0]} · misma carpeta del PDF`;
  } else {
    destino.textContent = `Se guardará junto a cada PDF (${carpetas.length} carpetas de origen).`;
  }
  destino.title = carpetas.join(" | ");
  destino.hidden = false;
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
  if (!entrada.local && entrada.id) {
    try {
      await api("/api/entrada/" + entrada.id, { method: "DELETE" });
    } catch (e) {
      aviso(e.message);
    }
  }
  estado.entradas = estado.entradas.filter((e) => e !== entrada);
  pintarLista();
}

// --- elegir / subir ---------------------------------------------------------
async function elegirNativo() {
  if (estado.procesando) return;
  try {
    const datos = await api("/api/elegir", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
    if (datos.cancelado) return;
    if (!datos.archivos || !datos.archivos.length) {
      if (datos.disponible === false) {
        aviso("No se pudo abrir el diálogo del sistema; usa el navegador o elige la carpeta manualmente.");
      }
      return;
    }
    for (const archivo of datos.archivos) {
      if (!estado.entradas.some((e) => e.ruta === archivo.ruta)) {
        estado.entradas.push(Object.assign({ local: true }, archivo));
      }
    }
    pintarLista();
  } catch (e) {
    aviso(e.message);
  }
}

async function subirArchivos(archivos) {
  const pdfs = [...archivos].filter((f) => f.type === "application/pdf" || /\.pdf$/i.test(f.name));
  if (!pdfs.length) { aviso("Elige archivos PDF."); return; }
  for (const archivo of pdfs) {
    if (archivo.size > 300 * 1024 * 1024) { aviso(`${archivo.name} supera los 300 MB.`); continue; }
    const provisional = { id: null, nombre: archivo.name, subiendo: true, paginas: 0,
                          tamano: archivo.size, local: false };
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
const elegir = () => { if (MODO === "escritorio") elegirNativo(); else selector.click(); };

zona.addEventListener("click", elegir);
zona.addEventListener("keydown", (e) => {
  if (e.key === "Enter" || e.key === " ") { e.preventDefault(); elegir(); }
});
selector.addEventListener("change", () => { subirArchivos(selector.files); selector.value = ""; });

for (const evento of ["dragenter", "dragover"]) {
  zona.addEventListener(evento, (e) => {
    e.preventDefault();
    if (MODO === "navegador") zona.classList.add("arrastrando");
  });
}
for (const evento of ["dragleave", "drop"]) {
  zona.addEventListener(evento, (e) => { e.preventDefault(); zona.classList.remove("arrastrando"); });
}
zona.addEventListener("drop", (e) => {
  if (MODO === "escritorio") { aviso("En la ventana usa «Elegir PDF» para guardar junto al original."); return; }
  if (e.dataTransfer) subirArchivos(e.dataTransfer.files);
});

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
function log(texto) {
  const consola = $("consola");
  if (consola.dataset.vacio !== "no") { consola.textContent = ""; consola.dataset.vacio = "no"; }
  consola.textContent += (consola.textContent ? SALTO : "") + texto;
  consola.scrollTop = consola.scrollHeight;
}

function fase(texto, clase) {
  const el = $("fase");
  el.textContent = texto;
  el.className = "fase" + (clase ? " " + clase : "");
}

function filaTabla(fila, indice, resumen) {
  const tr = document.createElement("tr");

  const tdArchivo = document.createElement("td");
  const enlace = document.createElement("a");
  enlace.href = `/api/archivo/${resumen.id}/${indice}?t=${encodeURIComponent(estado.token)}`;
  enlace.textContent = fila.archivo;
  enlace.title = fila.carpeta ? `${fila.carpeta}/${fila.archivo}` : fila.archivo;
  tdArchivo.append(enlace);

  const tdNombre = document.createElement("td");
  tdNombre.textContent = fila.nombre || "—";

  const tdMetodo = document.createElement("td");
  tdMetodo.textContent = fila.metodo || "—";

  const tdPeso = document.createElement("td");
  tdPeso.className = "peso";
  tdPeso.textContent = formatear(fila.peso || 0);

  const tdAccion = document.createElement("td");
  tdAccion.className = "acciones-fila";
  const descargar = document.createElement("a");
  descargar.href = enlace.href;
  descargar.textContent = "Descargar";
  descargar.setAttribute("download", fila.archivo);
  tdAccion.append(descargar);
  if (fila.carpeta) {
    const ver = document.createElement("button");
    ver.type = "button";
    ver.className = "enlace-boton";
    ver.textContent = "Carpeta";
    ver.title = fila.carpeta;
    ver.addEventListener("click", () => abrirCarpeta(fila.carpeta));
    tdAccion.append(ver);
  }

  tr.append(tdArchivo, tdNombre, tdMetodo, tdPeso, tdAccion);
  return tr;
}

function chip(texto, clase) {
  const elemento = document.createElement("span");
  elemento.textContent = texto;
  if (clase) elemento.className = clase;
  $("resumen-datos").append(elemento);
}

function mostrarResultados(resumen) {
  estado.resultado = resumen;
  const cuerpo = $("cuerpo-tabla");
  cuerpo.textContent = "";
  resumen.archivos.forEach((fila, indice) => cuerpo.append(filaTabla(fila, indice, resumen)));

  const datos = $("resumen-datos");
  datos.textContent = "";
  chip(`${resumen.generados} PDF`, "destacado");
  chip(`${formatear(resumen.peso_total || 0)} en total`);
  chip(`${resumen.paginas} páginas`);
  if (resumen.segundos) chip(`${resumen.segundos.toFixed(1)} s`);
  if (resumen.local && resumen.carpeta) chip(`Guardado en ${carpetaCorta(resumen.carpeta)}`);
  datos.hidden = false;

  const zip = $("descargar-zip");
  const csv = $("descargar-csv");
  zip.hidden = false;
  zip.href = `/api/zip/${resumen.id}?t=${encodeURIComponent(estado.token)}`;
  csv.hidden = false;
  csv.href = `/api/registro/${resumen.id}?t=${encodeURIComponent(estado.token)}`;
  $("abrir-carpeta").hidden = !(resumen.local && resumen.carpeta);
  $("abrir-carpeta").dataset.carpeta = resumen.carpeta || "";

  if (resumen.avisos && resumen.avisos.length) {
    $("avisos").textContent = resumen.avisos.join(SALTO);
    $("avisos").hidden = false;
  } else {
    $("avisos").hidden = true;
  }
  if (resumen.local && resumen.carpeta) {
    $("subtitulo").textContent = `Guardado en ${carpetaCorta(resumen.carpeta)}`;
  }
}

async function abrirCarpeta(carpeta) {
  if (!carpeta) return;
  try {
    await api("/api/abrir-carpeta", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ carpeta }),
    });
  } catch (e) {
    aviso(e.message);
  }
}

$("abrir-carpeta").addEventListener("click", () => abrirCarpeta($("abrir-carpeta").dataset.carpeta));

$("misma_carpeta").addEventListener("change", pintarDestino);

$("procesar").addEventListener("click", async () => {
  if (estado.procesando) return;
  const listos = estado.entradas.filter((e) => !e.subiendo);
  if (!listos.length) return;
  estado.procesando = true;
  pintarLista();
  $("resultados").hidden = false;
  $("cuerpo-tabla").innerHTML = '<tr class="fila-vacia"><td colspan="5">Procesando…</td></tr>';
  $("resumen-datos").hidden = true;
  $("avisos").hidden = true;
  $("barra").hidden = false;
  $("relleno").style.width = "0%";
  $("consola").textContent = "";
  delete $("consola").dataset.vacio;
  fase("procesando…", "activa");
  $("estado").textContent = "Procesando…";
  if (estado.fuente) { estado.fuente.close(); estado.fuente = null; }

  const ids = listos.filter((e) => !e.local && e.id).map((e) => e.id);
  const rutas = listos.filter((e) => e.local).map((e) => e.ruta);
  try {
    const datos = await api("/api/procesar", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        ids,
        rutas,
        misma_carpeta: $("misma_carpeta").checked,
        opciones: opcionesActuales(),
      }),
    });
    estado.trabajo = datos.id;
    escuchar(datos.id, datos.paginas);
  } catch (e) {
    aviso(e.message);
    estado.procesando = false;
    fase("error", "error");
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
    } else if (datos.tipo === "fin") {
      terminar();
      $("relleno").style.width = "100%";
      fase("completado", "lista");
      $("estado").textContent = `Listo: ${datos.resumen.procesadas} PDF generados.`;
      mostrarResultados(datos.resumen);
    } else if (datos.tipo === "error") {
      terminar();
      fase("error", "error");
      $("estado").textContent = "Error.";
      aviso(datos.mensaje);
    }
  };
  fuente.onerror = () => {
    if (!estado.procesando) return;
    fetch(`/api/estado/${id}?t=${encodeURIComponent(estado.token)}`)
      .then((r) => r.json())
      .then((res) => {
        if (res.estado === "listo") {
          terminar();
          fase("completado", "lista");
          $("estado").textContent = `Listo: ${res.procesadas} PDF generados.`;
          mostrarResultados(res);
        } else if (res.estado === "error") {
          terminar();
          fase("error", "error");
          aviso(res.error || "Error.");
        }
      })
      .catch(() => {});
  };
}

function terminar() {
  estado.procesando = false;
  if (estado.fuente) { estado.fuente.close(); estado.fuente = null; }
  pintarLista();
}

// --- inicio -----------------------------------------------------------------
(async function iniciar() {
  if (MODO === "escritorio") {
    $("zona-texto").innerHTML = "<strong>Elegir PDF…</strong>";
    $("zona-ayuda").textContent = "se guardan junto al PDF original · varios a la vez";
    $("opcion-misma").hidden = false;
    $("chip-modo").textContent = "Ventana · local";
    $("pie-modo").textContent = "Ventana propia · sin conexión";
    document.title = "Separar certificados";
  } else {
    $("chip-modo").textContent = "Navegador · local";
  }
  try {
    const info = await api("/api/version");
    $("version").textContent = info.version;
  } catch (_) {
    $("version").textContent = "";
  }
  pintarLista();
})();
