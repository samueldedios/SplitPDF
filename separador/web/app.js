"use strict";

// --- estado -----------------------------------------------------------------
const params = new URLSearchParams(location.search);
const MODO = location.pathname.indexOf("/escritorio") === 0 ? "escritorio" : "navegador";

const IDIOMAS = ["es", "en", "pt"];
const DINAMICOS = new Set(["estado", "consola", "fase"]);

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

let idioma = "es";
let catalogo = {};

// --- idiomas ----------------------------------------------------------------
function idiomaPreferido() {
  const guardado = (localStorage.getItem("idioma") || "").toLowerCase();
  if (IDIOMAS.includes(guardado)) return guardado;
  const preferidos = navigator.languages && navigator.languages.length
    ? navigator.languages
    : [navigator.language || "es"];
  for (const preferido of preferidos) {
    const base = String(preferido).toLowerCase().split("-")[0];
    if (IDIOMAS.includes(base)) return base;
  }
  return "es";
}

async function cargarCatalogo(codigo) {
  const respuesta = await fetch("idiomas/" + codigo + ".json", { cache: "no-cache" });
  if (!respuesta.ok) throw new Error("No se pudo cargar el idioma " + codigo);
  return respuesta.json();
}

function t(clave, datos) {
  let texto = catalogo[clave];
  if (texto === undefined) return clave;
  if (datos) {
    for (const nombre in datos) {
      texto = texto.split("{" + nombre + "}").join(String(datos[nombre]));
    }
  }
  return texto;
}

function tn(clave, numero, datos) {
  const categoria = new Intl.PluralRules(idioma).select(numero);
  const sufijo = categoria === "one" ? "_uno" : "_otros";
  const conPlural = clave + sufijo;
  const elegida = catalogo[conPlural] !== undefined ? conPlural : clave;
  return t(elegida, Object.assign({ n: numero }, datos || {}));
}

function aplicarIdioma() {
  document.documentElement.lang = idioma;
  document.querySelectorAll("[data-i18n]").forEach((elemento) => {
    if (DINAMICOS.has(elemento.id)) return;
    elemento.textContent = t(elemento.dataset.i18n);
  });
  document.querySelectorAll("[data-i18n-aria]").forEach((elemento) => {
    elemento.setAttribute("aria-label", t(elemento.dataset.i18nAria));
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((elemento) => {
    elemento.setAttribute("placeholder", t(elemento.dataset.i18nPlaceholder));
  });
  $("idioma").value = idioma;
}

async function cambiarIdioma(codigo) {
  if (!IDIOMAS.includes(codigo)) return;
  idioma = codigo;
  localStorage.setItem("idioma", codigo);
  try {
    catalogo = await cargarCatalogo(codigo);
  } catch (_) {
    /* se conserva el catálogo anterior */
  }
  aplicarIdioma();
  aplicarTema();
  if (!estado.procesando) {
    if (!estado.entradas.length) {
      $("consola").textContent = t("consola.vacio");
      delete $("consola").dataset.vacio;
    }
    fase($("fase").dataset.clave || "fase.espera");
    if (estado.resultado && estado.resultado.local && estado.resultado.carpeta) {
      $("subtitulo").textContent = t("resumen.guardado", {
        carpeta: carpetaCorta(estado.resultado.carpeta),
      });
    }
    pintarLista();
  }
}

// --- utilidades -------------------------------------------------------------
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
    let codigo = "generico";
    try {
      const datos = await respuesta.json();
      mensaje = datos.error || mensaje;
      codigo = datos.codigo || codigo;
    } catch (_) { /* sin cuerpo */ }
    const fallo = new Error(mensaje);
    fallo.codigo = codigo;
    throw fallo;
  }
  return respuesta.json();
}

// --- diálogos (bienvenida y errores) ---------------------------------------
const ICONO_OK = '<svg viewBox="0 0 48 48" role="img" aria-hidden="true">'
  + '<circle cx="24" cy="24" r="21" fill="#16a34a"/>'
  + '<path d="M14 24.5l6.6 6.6L34.5 17" fill="none" stroke="#fff" stroke-width="4.2" '
  + 'stroke-linecap="round" stroke-linejoin="round"/></svg>';

function abrirDialogo(titulo, bloques, boton, opciones = {}) {
  const dialogo = $("dialogo");
  const icono = $("dlg-icono");
  if (opciones.icono) {
    icono.innerHTML = ICONO_OK;
    icono.hidden = false;
  } else {
    icono.hidden = true;
    icono.textContent = "";
  }
  const extra = $("dlg-extra");
  if (opciones.extra) {
    extra.textContent = opciones.extra.texto;
    extra.hidden = false;
    extra.onclick = () => { opciones.extra.accion(); };
  } else {
    extra.hidden = true;
    extra.onclick = null;
  }
  $("dlg-titulo").textContent = titulo;
  const cuerpo = $("dlg-cuerpo");
  cuerpo.textContent = "";
  for (const bloque of bloques) {
    let nodo;
    if (bloque.ul) {
      nodo = document.createElement("ul");
      for (const item of bloque.ul) {
        const li = document.createElement("li");
        li.textContent = item;
        nodo.append(li);
      }
    } else if (bloque.h3) {
      nodo = document.createElement("h3");
      nodo.textContent = bloque.h3;
    } else if (bloque.pre) {
      nodo = document.createElement("pre");
      nodo.textContent = bloque.pre;
    } else {
      nodo = document.createElement("p");
      nodo.textContent = bloque.p || "";
    }
    cuerpo.append(nodo);
  }
  $("dlg-ok").textContent = boton || t("dlg.cerrar");
  if (typeof dialogo.showModal === "function") {
    if (!dialogo.open) dialogo.showModal();
  } else {
    dialogo.setAttribute("open", "");
  }
  $("dlg-ok").focus();
}

function mostrarError(codigo, detalle) {
  const clave = catalogo["error." + codigo + ".titulo"]
    ? "error." + codigo
    : "error.generico";
  const bloques = [
    { p: t(clave + ".causa") },
    { h3: t("error.que_hacer") },
    { p: t(clave + ".solucion") },
  ];
  if (detalle) bloques.push({ h3: t("error.detalle") }, { pre: String(detalle) });
  abrirDialogo(t("error.titulo") + " · " + t(clave + ".titulo"), bloques, t("dlg.cerrar"));
}

function mostrarAcerca() {
  const version = $("version").textContent || "";
  abrirDialogo(t("acerca.titulo"), [
    { p: t("acerca.version", { version }) },
    { h3: t("acerca.licencia") },
    { p: t("acerca.licencia_texto") },
    { h3: t("acerca.funciona") },
    { p: t("acerca.funciona_texto") },
    { h3: t("acerca.autor") },
    { p: t("acerca.autor_texto") },
    { p: t("acerca.derechos") },
  ], t("dlg.cerrar"));
}

async function preferenciasLeer() {
  try {
    const respuesta = await fetch("/api/preferencias", { headers: { "X-Token": estado.token } });
    if (respuesta.ok) return await respuesta.json();
  } catch (_) { /* sin servidor: se usa localStorage */ }
  return { bienvenida: localStorage.getItem("bienvenida") || "" };
}

async function preferenciasGuardar(datos) {
  for (const clave in datos) localStorage.setItem(clave, String(datos[clave]));
  try {
    await fetch("/api/preferencias", {
      method: "POST",
      headers: { "X-Token": estado.token, "Content-Type": "application/json" },
      body: JSON.stringify(datos),
    });
  } catch (_) { /* queda la copia local */ }
}

async function mostrarBienvenida(forzar) {
  let info;
  try {
    const respuesta = await fetch("/api/novedades?idioma=" + encodeURIComponent(idioma));
    if (!respuesta.ok) return;
    info = await respuesta.json();
  } catch (_) {
    return;
  }
  // La preferencia vive en el servidor: el puerto cambia en cada arranque y
  // localStorage no se comparte entre orígenes distintos.
  const prefs = await preferenciasLeer();
  if (!forzar && prefs.bienvenida === info.version) return;
  await preferenciasGuardar({ bienvenida: info.version });
  abrirDialogo(t("bienvenida.titulo"), [
    { p: t("bienvenida.version", { version: info.version }) },
    { h3: t("bienvenida.novedades") },
    { ul: info.cambios },
  ], t("bienvenida.empezar"));
}

// --- tema -------------------------------------------------------------------
function aplicarTema() {
  const oscuroSistema = matchMedia("(prefers-color-scheme: dark)").matches;
  const oscuro = estado.tema === "oscuro" || (estado.tema === "auto" && oscuroSistema);
  document.documentElement.dataset.tema = oscuro ? "oscuro" : "claro";
  $("tema").setAttribute("data-i18n-aria", oscuro ? "tema.claro" : "tema.oscuro");
  $("tema").setAttribute("aria-label", t(oscuro ? "tema.claro" : "tema.oscuro"));
}

// --- lista de archivos ------------------------------------------------------
function pintarLista() {
  const lista = $("lista");
  lista.textContent = "";
  const vacio = estado.entradas.length === 0;
  document.body.classList.toggle("vista-inicio", vacio);
  if (vacio) {
    estado.finalizado = false;
    $("reiniciar").hidden = true;
    limpiarResultados();
    $("barra").hidden = true;
    $("relleno").style.width = "0%";
    fase("fase.espera");
    marcarPaso(1);
  } else if (!estado.finalizado) {
    marcarPaso(2);
  }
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
      meta.textContent = t("lista.subiendo");
    } else {
      const detalle = t("lista.meta", {
        paginas: entrada.paginas,
        tamano: formatear(entrada.tamano),
      });
      meta.textContent = entrada.local && entrada.carpeta
        ? `${detalle} · ${carpetaCorta(entrada.carpeta)}`
        : detalle;
    }
    datos.append(nombre, meta);

    const quitar = document.createElement("button");
    quitar.type = "button";
    quitar.className = "quitar";
    quitar.textContent = "✕";
    quitar.setAttribute("aria-label", t("lista.quitar", { nombre: entrada.nombre }));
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
  const texto = $("destino-texto");
  const cambiar = $("destino-cambiar");
  const listas = estado.entradas.filter((e) => !e.subiendo);
  if (!listas.length) {
    destino.hidden = true;
    return;
  }
  const carpetas = [...new Set(listas.map((e) => e.carpeta).filter(Boolean))];
  const subcarpeta = !$("misma_carpeta").checked;
  if (!carpetas.length) {
    // PDF subidos o arrastrados: el navegador no da la ruta original, así que
    // se guardan en la carpeta de salida configurada.
    texto.textContent = t("destino.descargas", { carpeta: estado.salida || "" });
    destino.title = estado.salida || "";
    cambiar.hidden = false;
  } else if (carpetas.length === 1) {
    texto.textContent = t(subcarpeta ? "destino.subcarpeta" : "destino.misma",
                          { carpeta: carpetas[0] });
    destino.title = carpetas[0];
    cambiar.hidden = true;
  } else {
    texto.textContent = t("destino.varias", { n: carpetas.length });
    destino.title = carpetas.join(" | ");
    cambiar.hidden = true;
  }
  destino.hidden = false;
}

async function cambiarCarpetaSalida() {
  try {
    const datos = await api("/api/elegir-carpeta", { method: "POST" });
    if (datos.cancelado) return;
    estado.salida = datos.carpeta || estado.salida;
    pintarDestino();
  } catch (e) {
    aviso(e.message);
  }
}

function actualizarBoton() {
  const listos = estado.entradas.filter((e) => !e.subiendo).length;
  $("procesar").disabled = estado.procesando || listos === 0;
  const varios = estado.entradas.length > 1;
  $("revisar").disabled = varios;
  $("opcion-revisar").title = varios ? t("revision.solo_uno") : "";
  if (!estado.procesando) {
    $("estado").textContent = listos === 0 ? t("estado.anade") : tn("estado.listo", listos);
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
    const datos = await api("/api/elegir", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: "{}",
    });
    if (datos.cancelado) return;
    if (!datos.archivos || !datos.archivos.length) {
      if (datos.disponible === false) aviso(t("aviso.sin_dialogo"));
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
  if (!pdfs.length) { aviso(t("aviso.elige_pdf")); return; }
  for (const archivo of pdfs) {
    if (archivo.size > 300 * 1024 * 1024) {
      aviso(t("aviso.muy_grande", { nombre: archivo.name }));
      continue;
    }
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
      if (!respuesta.ok) {
        const fallo = new Error(datos.error || t("aviso.subir_fallo"));
        fallo.codigo = datos.codigo || "generico";
        throw fallo;
      }
      Object.assign(provisional, datos, { subiendo: false });
    } catch (e) {
      estado.entradas = estado.entradas.filter((x) => x !== provisional);
      mostrarError(e.codigo, e.message);
    }
    pintarLista();
  }
}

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

function fase(clave, clase) {
  const el = $("fase");
  el.dataset.clave = clave;
  el.textContent = t(clave);
  el.className = "fase" + (clase ? " " + clase : "");
}

function mostrarExito(resumen) {
  const bloques = [{
    p: t("exito.resumen", { pdfs: resumen.generados, paginas: resumen.paginas }),
  }];
  const detalle = [];
  if (resumen.segundos) detalle.push(t("exito.tiempo", { segundos: resumen.segundos.toFixed(1) }));
  if (resumen.peso_total) detalle.push(formatear(resumen.peso_total));
  if (detalle.length) bloques.push({ p: detalle.join(" · ") });
  if (resumen.carpeta) {
    bloques.push({ p: t("resumen.guardado", { carpeta: resumen.carpeta }) });
  }
  let extra = null;
  if (resumen.carpeta) {
    const carpeta = resumen.carpeta;
    extra = { texto: t("accion.abrir_carpeta"), accion: () => abrirCarpeta(carpeta) };
  } else if (resumen.id) {
    extra = {
      texto: t("exito.descargar_zip"),
      accion: () => window.open(`/api/zip/${resumen.id}?t=${encodeURIComponent(estado.token)}`, "_blank"),
    };
  }
  abrirDialogo(t("exito.titulo"), bloques, t("dlg.cerrar"), { icono: true, extra });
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
  descargar.textContent = t("accion.descargar");
  descargar.setAttribute("download", fila.archivo);
  tdAccion.append(descargar);
  if (fila.carpeta) {
    const ver = document.createElement("button");
    ver.type = "button";
    ver.className = "enlace-boton";
    ver.textContent = t("accion.carpeta");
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
  chip(tn("resumen.pdf", resumen.generados), "destacado");
  chip(t("resumen.total", { tamano: formatear(resumen.peso_total || 0) }));
  chip(tn("resumen.paginas", resumen.paginas));
  if (resumen.segundos) chip(`${resumen.segundos.toFixed(1)} s`);
  if (resumen.carpeta) {
    chip(t("resumen.guardado", { carpeta: carpetaCorta(resumen.carpeta) }));
  }
  datos.hidden = false;

  const zip = $("descargar-zip");
  const csv = $("descargar-csv");
  zip.hidden = false;
  zip.href = `/api/zip/${resumen.id}?t=${encodeURIComponent(estado.token)}`;
  csv.hidden = false;
  csv.href = `/api/registro/${resumen.id}?t=${encodeURIComponent(estado.token)}`;
  $("abrir-carpeta").hidden = !resumen.carpeta;
  $("abrir-carpeta").dataset.carpeta = resumen.carpeta || "";

  if (resumen.avisos && resumen.avisos.length) {
    $("avisos").textContent = resumen.avisos.join(SALTO);
    $("avisos").hidden = false;
  } else {
    $("avisos").hidden = true;
  }
  if (resumen.carpeta) {
    $("subtitulo").textContent = t("resumen.guardado", { carpeta: carpetaCorta(resumen.carpeta) });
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

// --- eventos ----------------------------------------------------------------
function conectarZona(idZona, idSelector, idBoton) {
  const zona = $(idZona);
  const selector = $(idSelector);
  const elegir = () => { if (MODO === "escritorio") elegirNativo(); else selector.click(); };

  zona.addEventListener("click", (e) => {
    if (e.target.closest("button")) return;
    elegir();
  });
  zona.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); elegir(); }
  });
  if (idBoton) {
    $(idBoton).addEventListener("click", (e) => { e.stopPropagation(); elegir(); });
  }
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
    // En la ventana el archivo se sube al servidor local y se entrega en ZIP
    // (el navegador no expone la ruta real); para guardar junto al original
    // está «Elegir PDF».
    if (estado.procesando) return;
    if (e.dataTransfer && e.dataTransfer.files.length) subirArchivos(e.dataTransfer.files);
  });
}

function marcarPaso(numero) {
  for (const n of [1, 2, 3]) {
    const paso = $("paso-" + n);
    if (!paso) continue;
    paso.classList.toggle("activo", n === numero);
    paso.classList.toggle("hecho", n < numero);
  }
}

function mostrarManual() {
  abrirDialogo(t("manual.titulo"), [
    { p: t("manual.intro") },
    { h3: t("manual.paso1") }, { p: t("manual.paso1.texto") },
    { h3: t("manual.paso2") }, { p: t("manual.paso2.texto") },
    { h3: t("manual.paso3") }, { p: t("manual.paso3.texto") },
    { h3: t("manual.opciones") }, { ul: [t("manual.opciones.a"), t("manual.opciones.b"),
                                        t("manual.opciones.c")] },
    { h3: t("manual.carpeta") }, { p: t("manual.carpeta.texto") },
  ], t("dlg.cerrar"));
}

function conectar() {
  conectarZona("zona", "archivos", null);
  conectarZona("zona-inicio", "archivos-inicio", "elegir-inicio");

  $("idioma").addEventListener("change", (e) => cambiarIdioma(e.target.value));
  $("ver-novedades").addEventListener("click", () => mostrarBienvenida(true));
  $("dlg-extra").addEventListener("click", () => $("dialogo").close());
  $("destino-cambiar").addEventListener("click", cambiarCarpetaSalida);
  $("acerca").addEventListener("click", mostrarAcerca);
  $("manual").addEventListener("click", mostrarManual);
  $("dlg-ok").addEventListener("click", () => $("dialogo").close());
  // Cerrar al pulsar fuera de la tarjeta (Esc ya lo cierra de forma nativa).
  $("dialogo").addEventListener("click", (evento) => {
    const caja = $("dialogo").getBoundingClientRect();
    const fuera = evento.clientX < caja.left || evento.clientX > caja.right
      || evento.clientY < caja.top || evento.clientY > caja.bottom;
    if (fuera) $("dialogo").close();
  });
  $("tema").addEventListener("click", () => {
    const actual = document.documentElement.dataset.tema === "oscuro";
    estado.tema = actual ? "claro" : "oscuro";
    localStorage.setItem("tema", estado.tema);
    aplicarTema();
    preferenciasGuardar({ tema: estado.tema }).catch(() => {});
  });
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", aplicarTema);
  $("misma_carpeta").addEventListener("change", pintarDestino);
  $("abrir-carpeta").addEventListener("click", () => abrirCarpeta($("abrir-carpeta").dataset.carpeta));
  $("procesar").addEventListener("click", alPulsarProcesar);
  $("reiniciar").addEventListener("click", reiniciar);
  $("revisar").addEventListener("change", () => {
    preferenciasGuardar({ revisar: $("revisar").checked ? "1" : "0" }).catch(() => {});
  });
  $("rev-cancelar").addEventListener("click", () => $("revision").close());
  $("rev-crear").addEventListener("click", crearRevisados);
}

// --- ejecución del trabajo --------------------------------------------------
async function procesar(nombres) {
  if (estado.procesando) return;
  const listos = estado.entradas.filter((e) => !e.subiendo);
  if (!listos.length) return;
  estado.procesando = true;
  pintarLista();
  $("resultados").hidden = false;
  const cuerpo = $("cuerpo-tabla");
  cuerpo.textContent = "";
  const fila = document.createElement("tr");
  fila.className = "fila-vacia";
  const celda = document.createElement("td");
  celda.colSpan = 5;
  celda.textContent = t("tabla.procesando");
  fila.append(celda);
  cuerpo.append(fila);
  $("resumen-datos").hidden = true;
  $("avisos").hidden = true;
  $("barra").hidden = false;
  $("relleno").style.width = "0%";
  $("consola").textContent = "";
  delete $("consola").dataset.vacio;
  fase("fase.procesando", "activa");
  $("estado").textContent = t("estado.procesando");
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
        nombres: nombres || null,
      }),
    });
    estado.trabajo = datos.id;
    escuchar(datos.id, datos.paginas);
  } catch (e) {
    mostrarError(e.codigo, e.message);
    estado.procesando = false;
    fase("fase.error", "error");
    pintarLista();
  }
}

async function alPulsarProcesar() {
  if (estado.procesando) return;
  const listos = estado.entradas.filter((e) => !e.subiendo);
  if (!listos.length) return;
  if ($("revisar").checked && listos.length === 1) return revisarNombres();
  return procesar();
}

async function revisarNombres() {
  const listos = estado.entradas.filter((e) => !e.subiendo);
  const ids = listos.filter((e) => !e.local && e.id).map((e) => e.id);
  const rutas = listos.filter((e) => e.local).map((e) => e.ruta);
  try {
    const datos = await api("/api/vista-previa", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ids, rutas, opciones: opcionesActuales() }),
    });
    pintarRevision(datos.paginas || []);
    $("revision").showModal();
  } catch (e) {
    mostrarError(e.codigo, e.message);
  }
}

function pintarRevision(paginas) {
  const cuerpo = $("rev-cuerpo");
  cuerpo.textContent = "";
  for (const pagina of paginas) {
    const fila = document.createElement("tr");
    const numero = document.createElement("td");
    numero.textContent = String(pagina.pagina);
    numero.className = "rev-num";
    const celda = document.createElement("td");
    const campo = document.createElement("input");
    campo.type = "text";
    campo.className = "rev-nombre";
    campo.value = pagina.nombre || "";
    campo.maxLength = 80;
    campo.dataset.pagina = String(pagina.pagina);
    campo.placeholder = t("revision.sin_nombre");
    campo.setAttribute("aria-label", t("revision.nombre"));
    celda.append(campo);
    const metodo = document.createElement("td");
    metodo.className = "rev-metodo";
    metodo.textContent = pagina.metodo || "";
    fila.append(numero, celda, metodo);
    cuerpo.append(fila);
  }
  $("rev-vacio").hidden = paginas.length > 0;
  $("rev-crear").disabled = paginas.length === 0;
}

async function crearRevisados() {
  const nombres = [...$("rev-cuerpo").querySelectorAll("input.rev-nombre")].map((campo) => ({
    pagina: Number(campo.dataset.pagina),
    nombre: campo.value.trim(),
  }));
  $("revision").close();
  await procesar(nombres);
}

function limpiarResultados() {
  const cuerpo = $("cuerpo-tabla");
  cuerpo.textContent = "";
  const fila = document.createElement("tr");
  fila.className = "fila-vacia";
  const celda = document.createElement("td");
  celda.colSpan = 5;
  celda.textContent = t("tabla.vacia");
  fila.append(celda);
  cuerpo.append(fila);
  $("resumen-datos").hidden = true;
  $("avisos").hidden = true;
  for (const id of ["abrir-carpeta", "descargar-zip", "descargar-csv"]) {
    $(id).hidden = true;
  }
}

function reiniciar() {
  if (estado.procesando) return;
  for (const entrada of estado.entradas) {
    if (entrada.id) {
      api(`/api/entrada/${entrada.id}`, { method: "DELETE" }).catch(() => {});
    }
  }
  estado.entradas = [];
  estado.finalizado = false;
  estado.trabajo = null;
  if (estado.fuente) { estado.fuente.close(); estado.fuente = null; }
  limpiarResultados();
  $("barra").hidden = true;
  $("relleno").style.width = "0%";
  $("consola").textContent = t("consola.vacio");
  $("reiniciar").hidden = true;
  fase("fase.espera");
  $("estado").textContent = t("estado.anade");
  pintarLista();
  actualizarBoton();
  marcarPaso(1);
}

function escuchar(id, paginas) {
  const fuente = new EventSource(`/api/progreso/${id}?t=${encodeURIComponent(estado.token)}`);
  estado.fuente = fuente;
  fuente.onmessage = (evento) => {
    let datos;
    try { datos = JSON.parse(evento.data); } catch (_) { return; }
    if (datos.tipo === "pagina") {
      const total = datos.total || paginas || 1;
      $("relleno").style.width = Math.min(100, (datos.hechas / total) * 100).toFixed(1) + "%";
      $("estado").textContent = t("estado.pagina", {
        hechas: datos.hechas, total, archivo: datos.archivo,
      });
    } else if (datos.tipo === "archivo") {
      log(`— ${datos.nombre} (${datos.indice}/${datos.total}) —`);
    } else if (datos.tipo === "log") {
      log(datos.texto);
    } else if (datos.tipo === "fin") {
      terminar();
      $("relleno").style.width = "100%";
      fase("fase.completado", "lista");
      $("estado").textContent = t("estado.fin", { n: datos.resumen.procesadas });
      estado.finalizado = true;
      marcarPaso(3);
      $("reiniciar").hidden = false;
      mostrarResultados(datos.resumen);
      mostrarExito(datos.resumen);
    } else if (datos.tipo === "error") {
      terminar();
      fase("fase.error", "error");
      $("estado").textContent = t("estado.error");
      mostrarError(datos.codigo, datos.mensaje);
    }
  };
  fuente.onerror = () => {
    if (!estado.procesando) return;
    fetch(`/api/estado/${id}?t=${encodeURIComponent(estado.token)}`)
      .then((r) => r.json())
      .then((res) => {
        if (res.estado === "listo") {
          terminar();
          fase("fase.completado", "lista");
          $("estado").textContent = t("estado.fin", { n: res.procesadas });
          mostrarResultados(res);
        } else if (res.estado === "error") {
          terminar();
          fase("fase.error", "error");
          mostrarError(res.codigo || "generico", res.error);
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
function ajustarModo() {
  if (MODO === "escritorio") {
    const titulo = $("zona-texto").querySelector("strong");
    titulo.dataset.i18n = "zona.elegir";
    $("zona-ayuda").dataset.i18n = "zona.ayuda_escritorio";
    $("opcion-misma").hidden = false;
    $("chip-modo").dataset.i18n = "chip.ventana";
  } else {
    $("chip-modo").dataset.i18n = "chip.navegador";
  }
}

(async function iniciar() {
  idioma = idiomaPreferido();
  try {
    catalogo = await cargarCatalogo(idioma);
  } catch (_) {
    catalogo = {};
  }
  ajustarModo();
  aplicarIdioma();
  aplicarTema();
  conectar();
  fase("fase.espera");
  $("consola").textContent = t("consola.vacio");
  try {
    const info = await api("/api/version");
    $("version").textContent = info.version;
    estado.salida = info.salida || "";
  } catch (_) {
    $("version").textContent = "";
  }
  // El tema se guarda en el servidor: localStorage no sirve porque el puerto
  // cambia en cada arranque y con él el origen.
  try {
    const prefs = await preferenciasLeer();
    if (prefs.tema && prefs.tema !== estado.tema) {
      estado.tema = prefs.tema;
      localStorage.setItem("tema", prefs.tema);
      aplicarTema();
    }
    if (prefs.revisar === "0") $("revisar").checked = false;
  } catch (_) { /* sin preferencias guardadas */ }
  pintarLista();
  await mostrarBienvenida();
  // Enlace directo: .../#acerca abre el diálogo «Acerca de».
  if (location.hash === "#acerca") mostrarAcerca();
})();
