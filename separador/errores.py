"""Explicaciones de los errores más comunes.

La idea es que el usuario sepa **por qué** falló y **qué hacer**, no solo que
algo falló. La interfaz web usa los mismos códigos (`codigo`) para mostrar su
propio diálogo.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

IDIOMAS = ("es", "en", "pt")

# codigo -> {idioma: (titulo, causa, solucion)}
TEXTOS = {
    "pdf_cifrado": {
        "es": ("El PDF está protegido",
               "El archivo tiene contraseña o cifrado, así que no se puede leer su contenido.",
               "Ábrelo y quítale la protección (Imprimir > «Microsoft Print to PDF») o desbloquéalo y vuelve a intentarlo."),
        "en": ("The PDF is protected",
               "The file is password-protected or encrypted, so its content cannot be read.",
               "Open it and remove the protection (Print > “Microsoft Print to PDF”) or unlock it and try again."),
        "pt": ("O PDF está protegido",
               "O arquivo tem senha ou criptografia, por isso o conteúdo não pode ser lido.",
               "Abra e remova a proteção (Imprimir > «Microsoft Print to PDF») ou desbloqueie e tente novamente."),
    },
    "pdf_invalido": {
        "es": ("El archivo no es un PDF válido",
               "El contenido no parece un PDF o está dañado.",
               "Comprueba que abre en un lector de PDF; si está dañado, vuelve a descargarlo o expórtalo de nuevo."),
        "en": ("The file is not a valid PDF",
               "The content does not look like a PDF or it is damaged.",
               "Check that it opens in a PDF reader; if damaged, download or export it again."),
        "pt": ("O arquivo não é um PDF válido",
               "O conteúdo não parece um PDF ou está danificado.",
               "Verifique se abre em um leitor de PDF; se estiver danificado, baixe ou exporte novamente."),
    },
    "sin_texto": {
        "es": ("No se encontró texto en el PDF",
               "El PDF parece escaneado (solo imágenes) o el nombre está dibujado como imagen.",
               "Pasa una lista de nombres con --nombres, o indica el texto con --patron o --linea."),
        "en": ("No text found in the PDF",
               "The PDF looks scanned (images only) or the name is drawn as an image.",
               "Provide a name list with --nombres, or point to the text with --patron or --linea."),
        "pt": ("Nenhum texto encontrado no PDF",
               "O PDF parece digitalizado (somente imagens) ou o nome está desenhado como imagem.",
               "Passe uma lista de nomes com --nombres ou indique o texto com --patron ou --linea."),
    },
    "permisos": {
        "es": ("No se pudo guardar",
               "La carpeta de destino no admite escritura (permisos, unidad de solo lectura o archivo abierto).",
               "Elige otra carpeta con -o, cierra el PDF si está abierto, o mueve el archivo a una carpeta propia."),
        "en": ("Could not save",
               "The destination folder is not writable (permissions, read-only drive, or file in use).",
               "Choose another folder with -o, close the PDF if it is open, or move the file to your own folder."),
        "pt": ("Não foi possível salvar",
               "A pasta de destino não permite gravação (permissões, unidade somente leitura ou arquivo aberto).",
               "Escolha outra pasta com -o, feche o PDF se estiver aberto ou mova o arquivo para uma pasta sua."),
    },
    "no_encontrado": {
        "es": ("No se encontró el archivo",
               "La ruta indicada no existe o se movió.",
               "Revisa la ruta y arrastra el PDF de nuevo sobre el programa."),
        "en": ("File not found",
               "The given path does not exist or was moved.",
               "Check the path and drag the PDF onto the program again."),
        "pt": ("Arquivo não encontrado",
               "O caminho informado não existe ou foi movido.",
               "Verifique o caminho e arraste o PDF novamente para o programa."),
    },
    "puerto": {
        "es": ("No se pudo abrir el puerto",
               "Otra instancia del programa (u otro programa) está usando ese puerto.",
               "Usa --puerto 0 para elegir uno libre, o cierra la otra instancia."),
        "en": ("Could not open the port",
               "Another instance of the program (or another app) is using that port.",
               "Use --puerto 0 to pick a free one, or close the other instance."),
        "pt": ("Não foi possível abrir a porta",
               "Outra instância do programa (ou outro aplicativo) está usando essa porta.",
               "Use --puerto 0 para escolher uma livre ou feche a outra instância."),
    },
    "limite": {
        "es": ("El archivo es demasiado grande",
               "Supera el límite de 300 MB por PDF de la interfaz.",
               "Divídelo en partes o procésalo por consola, que no tiene ese límite."),
        "en": ("The file is too large",
               "It exceeds the 300 MB per PDF limit of the interface.",
               "Split it into parts or process it from the command line, which has no such limit."),
        "pt": ("O arquivo é muito grande",
               "Ultrapassa o limite de 300 MB por PDF da interface.",
               "Divida em partes ou processe pela linha de comando, que não tem esse limite."),
    },
    "idioma": {
        "es": ("No se pudo cargar el idioma",
               "No se encontró el archivo de traducción de la interfaz.",
               "El programa sigue en español. Reinstala o vuelve a descargar la versión."),
        "en": ("Could not load the language",
               "The interface translation file was not found.",
               "The program stays in Spanish. Reinstall or download the version again."),
        "pt": ("Não foi possível carregar o idioma",
               "O arquivo de tradução da interface não foi encontrado.",
               "O programa continua em espanhol. Reinstale ou baixe a versão novamente."),
    },
    "generico": {
        "es": ("Algo salió mal",
               "El programa no pudo completar la operación.",
               "Vuelve a intentarlo. Si sigue igual, copia el detalle técnico y abre una incidencia."),
        "en": ("Something went wrong",
               "The program could not complete the operation.",
               "Try again. If it keeps happening, copy the technical detail and open an issue."),
        "pt": ("Algo deu errado",
               "O programa não conseguiu concluir a operação.",
               "Tente novamente. Se continuar, copie o detalhe técnico e abra uma issue."),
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
