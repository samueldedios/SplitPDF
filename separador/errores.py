# -*- coding: utf-8 -*-
"""Explicaciones de los errores más comunes.

La idea es que el usuario sepa **por qué** falló y **qué hacer**, no solo que
algo falló. La interfaz web usa los mismos códigos (`codigo`) para mostrar su
propio diálogo.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

IDIOMAS = ("es", "en")

# codigo -> {idioma: (titulo, causa, solucion)}
TEXTOS = {
    "pdf_cifrado": {
        "es": ("El PDF está protegido",
               "El archivo tiene contraseña o cifrado, así que no se puede leer su contenido.",
               "Ábrelo y quítale la protección (Imprimir > «Microsoft Print to PDF») o desbloquéalo y vuelve a intentarlo."),
        "en": ("The PDF is protected",
               "The file is password-protected or encrypted, so its content cannot be read.",
               "Open it and remove the protection (Print > “Microsoft Print to PDF”) or unlock it and try again."),
    },
    "pdf_invalido": {
        "es": ("El archivo no es un PDF válido",
               "El contenido no parece un PDF o está dañado a medias.",
               "Comprueba que el archivo abre en un lector de PDF y, si está dañado, vuelve a descargarlo o expórtalo de nuevo."),
        "en": ("The file is not a valid PDF",
               "The content does not look like a PDF or it is partially damaged.",
               "Check that the file opens in a PDF reader; if it is damaged, download or export it again."),
    },
    "sin_texto": {
        "es": ("No se encontró texto en el PDF",
               "El PDF parece escaneado (solo imágenes) o el nombre está dibujado como imagen.",
               "Pasa una lista de nombres con --nombres, o indica el texto con --patron o --linea."),
        "en": ("No text found in the PDF",
               "The PDF looks scanned (images only) or the name is drawn as an image.",
               "Provide a name list with --nombres, or point to the text with --patron or --linea."),
    },
    "permisos": {
        "es": ("No se pudo guardar",
               "La carpeta de destino no admite escritura (permisos, unidad de solo lectura o archivo abierto).",
               "Elige otra carpeta con -o, cierra el PDF si está abierto, o mueve el archivo a una carpeta propia."),
        "en": ("Could not save",
               "The destination folder is not writable (permissions, read-only drive, or file in use).",
               "Choose another folder with -o, close the PDF if it is open, or move the file to your own folder."),
    },
    "no_encontrado": {
        "es": ("No se encontró el archivo",
               "La ruta indicada no existe o se movió.",
               "Revisa la ruta y arrastra el PDF de nuevo sobre el programa."),
        "en": ("File not found",
               "The given path does not exist or was moved.",
               "Check the path and drag the PDF onto the program again."),
    },
    "puerto": {
        "es": ("No se pudo abrir el puerto",
               "Otra instancia del programa (u otro programa) está usando ese puerto.",
               "Usa --puerto 0 para elegir uno libre, o cierra la otra instancia."),
        "en": ("Could not open the port",
               "Another instance of the program (or another app) is using that port.",
               "Use --puerto 0 to pick a free one, or close the other instance."),
    },
    "limite": {
        "es": ("El archivo es demasiado grande",
               "Supera el límite de 300 MB por PDF de la interfaz.",
               "Divídelo en partes o procésalo por consola, que no tiene ese límite."),
        "en": ("The file is too large",
               "It exceeds the 300 MB per PDF limit of the interface.",
               "Split it into parts or process it from the command line, which has no such limit."),
    },
    "idioma": {
        "es": ("No se pudo cargar el idioma",
               "No se encontró el archivo de traducción de la interfaz.",
               "El programa sigue en español. Reinstala o vuelve a descargar la versión."),
        "en": ("Could not load the language",
               "The interface translation file was not found.",
               "The program stays in Spanish. Reinstall or download the version again."),
    },
    "generico": {
        "es": ("Algo salió mal",
               "El programa no pudo completar la operación.",
               "Vuelve a intentarlo. Si sigue igual, copia el detalle técnico y abre una incidencia."),
        "en": ("Something went wrong",
               "The program could not complete the operation.",
               "Try again. If it keeps happening, copy the technical detail and open an issue."),
    },
}


@dataclass
class Explicacion:
    """Error traducido a lenguaje claro."""

    codigo: str
    titulo: str
    causa: str
    solucion: str
    detalle: str = ""

    def texto(self) -> str:
        partes = [self.causa, "", "¿Qué hacer?", self.solucion]
        if self.detalle:
            partes += ["", "Detalle: %s" % self.detalle]
        return "\n".join(partes)


def codigo_de(error: BaseException) -> str:
    """Clasifica una excepción en uno de los códigos conocidos."""
    nombre = type(error).__name__
    mensaje = str(error).lower()
    if nombre == "PDFCifrado" or "cifrad" in mensaje or "contraseña" in mensaje:
        return "pdf_cifrado"
    if nombre == "PDFError" or "no parece un pdf" in mensaje or "pdf" in mensaje and "válid" in mensaje:
        return "pdf_invalido"
    if isinstance(error, (PermissionError,)) or "permiso" in mensaje or "denegado" in mensaje:
        return "permisos"
    if isinstance(error, FileNotFoundError) or "no se encontr" in mensaje:
        return "no_encontrado"
    if "puerto" in mensaje:
        return "puerto"
    if "300 mb" in mensaje or "límite" in mensaje or "limite" in mensaje:
        return "limite"
    if "idioma" in mensaje:
        return "idioma"
    return "generico"


def explicar(error: BaseException, idioma: str = "es") -> Explicacion:
    """Devuelve el título, la causa y la solución de un error."""
    codigo = codigo_de(error)
    return explicar_codigo(codigo, idioma, detalle=str(error))


def explicar_codigo(codigo: str, idioma: str = "es",
                    detalle: Optional[str] = None) -> Explicacion:
    """Como `explicar`, pero partiendo de un código conocido."""
    if idioma not in IDIOMAS:
        idioma = "es"
    textos = TEXTOS.get(codigo) or TEXTOS["generico"]
    titulo, causa, solucion = textos.get(idioma) or textos["es"]
    return Explicacion(codigo=codigo, titulo=titulo, causa=causa,
                       solucion=solucion, detalle=detalle or "")
