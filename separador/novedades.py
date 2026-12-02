"""Novedades que muestra la ventana de bienvenida.

Un solo sitio para el texto: lo usa la interfaz web (`/api/novedades`) y la
ventana nativa del ejecutable. Al publicar una versión se añade una entrada
nueva al principio.
"""

NOVEDADES = [
    {
        "version": "4.0.1",
        "fecha": "2026-12-02",
        "es": [
            "Botón «Nuevo PDF» para volver a empezar sin cerrar el programa.",
            "Al quitar el PDF se limpian los resultados y la barra de progreso.",
        ],
        "en": [
            "New “New PDF” button to start over without closing the program.",
            "Results and progress bar are cleared when the PDF is removed.",
        ],
        "pt": [
            "Novo botão «Novo PDF» para começar de novo sem fechar o programa.",
            "Os resultados e a barra de progresso são limpos ao remover o PDF.",
        ],
    },
    {
        "version": "4.0",
        "fecha": "2026-12-02",
        "es": [
            "Pantalla de inicio con el PDF, la revisión y la creación explicados en tres pasos.",
            "Indicador de pasos en la cabecera y botón Elegir PDF en la zona de arrastre.",
            "Manual rápido dentro de la ventana, sin internet.",
        ],
        "en": [
            "Start screen explaining choose, review and create in three steps.",
            "Step indicator in the header and a Choose PDF button in the drop zone.",
            "Quick manual inside the window, no internet needed.",
        ],
        "pt": [
            "Tela inicial explicando escolher, revisar e criar em três passos.",
            "Indicador de passos na cabeceira e botão Escolher PDF na área de arraste.",
            "Manual rápido dentro da janela, sem internet.",
        ],
    },
    {
        "version": "3.12",
        "fecha": "2026-12-02",
        "es": [
            "Nuevo panel «Revisar nombres»: corrige los nombres antes de crear los archivos.",
            "La revisión está activada por defecto y se puede desactivar en la tarjeta de nombres.",
        ],
        "en": [
            "New “Review names” panel: fix the names before creating the files.",
            "Review is on by default and can be turned off in the names card.",
        ],
        "pt": [
            "Novo painel «Revisar nomes»: corrija os nomes antes de criar os arquivos.",
            "A revisão vem ativada por padrão e pode ser desligada no cartão de nomes.",
        ],
    },
    {
        "version": "3.11",
        "fecha": "2026-12-02",
        "es": [
            "Nueva imagen: tipografía Inter, paleta cálida y tarjetas más redondeadas.",
            "El tema claro u oscuro ahora se recuerda entre arranques.",
        ],
        "en": [
            "New look: Inter typeface, warm palette and rounder cards.",
            "Light or dark theme is now remembered between launches.",
        ],
        "pt": [
            "Nova aparência: tipografia Inter, paleta quente e cartões mais arredondados.",
            "O tema claro ou escuro agora é lembrado entre execuções.",
        ],
    },
    {
        "version": "3.10",
        "fecha": "2026-12-02",
        "es": [
            "La salida de los PDF arrastrados va a Documentos/PDF Split Certificates, no junto al ejecutable.",
            "Puedes elegir otra carpeta de salida desde la ventana; se recuerda.",
        ],
        "en": [
            "Output for dropped PDFs goes to Documents/PDF Split Certificates, not next to the executable.",
            "You can choose another output folder from the window; it is remembered.",
        ],
        "pt": [
            "A saída dos PDFs arrastados vai para Documentos/PDF Split Certificates, não junto ao executável.",
            "Você pode escolher outra pasta de saída na janela; ela é lembrada.",
        ],
    },
    {
        "version": "3.9",
        "fecha": "2026-12-02",
        "es": [
            "El nombre ya no se fusiona con el cargo de la línea siguiente.",
            "Los campos de formulario se eligen por su nombre: curso, correo o DNI se descartan.",
        ],
        "en": [
            "The name is no longer merged with the role on the next line.",
            "Form fields are chosen by their name: course, email or ID are discarded.",
        ],
        "pt": [
            "O nome não é mais fundido com o cargo da linha seguinte.",
            "Os campos de formulário são escolhidos pelo nome: curso, e-mail ou CPF são descartados.",
        ],
    },
    {
        "version": "3.8.2",
        "fecha": "2026-12-02",
        "es": [
            "Corregidos varios casos que podían colgar el programa o dejar una petición sin respuesta.",
            "«Abrir carpeta» ahora avisa cuando no puede abrirla.",
        ],
        "en": [
            "Fixed several cases that could hang the program or leave a request unanswered.",
            "“Open folder” now reports when it cannot open the folder.",
        ],
        "pt": [
            "Corrigidos vários casos que podiam travar o programa ou deixar uma requisição sem resposta.",
            "«Abrir pasta» agora avisa quando não consegue abrir.",
        ],
    },
    {
        "version": "3.8.1",
        "fecha": "2026-12-02",
        "es": [
            "Los PDF que arrastras se guardan en Descargas/PDF Split Certificates, no en una carpeta temporal.",
            "El aviso de destino ya no dice «0 carpetas de origen».",
        ],
        "en": [
            "Dropped PDFs are saved to Downloads/PDF Split Certificates, not a temporary folder.",
            "The destination hint no longer says “0 source folders”.",
        ],
        "pt": [
            "Os PDFs arrastados são salvos em Downloads/PDF Split Certificates, não em uma pasta temporária.",
            "O aviso de destino não diz mais «0 pastas de origem».",
        ],
    },
    {
        "version": "3.8",
        "fecha": "2026-12-02",
        "es": [
            "Arrastra y suelta los PDF sobre la ventana para añadirlos.",
            "Al terminar, un resumen con check verde y botón para abrir la carpeta o descargar el ZIP.",
        ],
        "en": [
            "Drag and drop the PDFs onto the window to add them.",
            "When finished, a summary with a green check and a button to open the folder or download the ZIP.",
        ],
        "pt": [
            "Arraste e solte os PDFs na janela para adicioná-los.",
            "Ao terminar, um resumo com check verde e botão para abrir a pasta ou baixar o ZIP.",
        ],
    },
    {
        "version": "3.7.1",
        "fecha": "2026-12-02",
        "es": [
            "Corregido el error 501 al separar justo después de elegir el PDF.",
            "El servidor ya no reutiliza conexiones con datos pendientes.",
        ],
        "en": [
            "Fixed the 501 error when splitting right after choosing the PDF.",
            "The server no longer reuses connections with pending data.",
        ],
        "pt": [
            "Corrigido o erro 501 ao separar logo após escolher o PDF.",
            "O servidor não reutiliza mais conexões com dados pendentes.",
        ],
    },
    {
        "version": "3.7",
        "fecha": "2026-12-02",
        "es": [
            "Interfaz en español, inglés y portugués.",
            "README en los tres idiomas, con selector de idioma.",
            "El idioma se detecta del sistema y se cambia en la cabecera.",
        ],
        "en": [
            "Interface in Spanish, English and Portuguese.",
            "README in all three languages, with a language switcher.",
            "The language is detected from the system and can be changed in the header.",
        ],
        "pt": [
            "Interface em espanhol, inglês e português.",
            "README nos três idiomas, com seletor de idioma.",
            "O idioma é detectado do sistema e pode ser alterado no cabeçalho.",
        ],
    },
    {
        "version": "3.6",
        "fecha": "2026-12-02",
        "es": [
            "Nuevo «Acerca de» en el pie: licencia, con qué funciona y datos del autor.",
            "Se abre también con .../#acerca.",
        ],
        "en": [
            "New “About” in the footer: license, what it works with, and author details.",
            "It also opens with .../#acerca.",
        ],
        "pt": [
            "Novo «Sobre» no rodapé: licença, com o que funciona e dados do autor.",
            "Também abre com .../#acerca.",
        ],
    },
    {
        "version": "3.5.1",
        "fecha": "2026-12-02",
        "es": [
            "La ventana de bienvenida ya no reaparece en cada arranque.",
            "La preferencia se guarda en el equipo, no en el navegador.",
            "Se puede cerrar con el botón, con Esc o pulsando fuera.",
        ],
        "en": [
            "The welcome window no longer reappears on every launch.",
            "The preference is stored on the computer, not in the browser.",
            "It can be closed with the button, Esc, or by clicking outside.",
        ],
        "pt": [
            "A janela de boas-vindas não reaparece mais a cada início.",
            "A preferência é salva no computador, não no navegador.",
            "Pode fechar com o botão, com Esc ou clicando fora.",
        ],
    },
    {
        "version": "3.5",
        "fecha": "2026-12-02",
        "es": [
            "Ventana de bienvenida con la versión y estos cambios.",
            "Avisos de error que explican la causa y cómo resolverla.",
            "Una sola ventana: la consola ya no aparece al abrir el programa.",
            "El resumen final también se muestra en una ventana.",
        ],
        "en": [
            "Welcome window with the version and these changes.",
            "Error dialogs that explain the cause and how to fix it.",
            "A single window: the console no longer appears when opening the app.",
            "The final summary is also shown in a window.",
        ],
        "pt": [
            "Janela de boas-vindas com a versão e estas mudanças.",
            "Avisos de erro que explicam a causa e como resolver.",
            "Uma única janela: o console não aparece mais ao abrir o programa.",
            "O resumo final também é mostrado em uma janela.",
        ],
    },
    {
        "version": "3.4",
        "fecha": "2026-12-01",
        "es": [
            "Nombre nuevo: PDF Split Certificates.",
            "Icono propio en la ventana, el ejecutable y la interfaz.",
            "Versión portable en carpeta, sin autoextracción.",
        ],
        "en": [
            "New name: PDF Split Certificates.",
            "Custom icon in the window, the executable and the interface.",
            "Portable folder version, without self-extraction.",
        ],
        "pt": [
            "Novo nome: PDF Split Certificates.",
            "Ícone próprio na janela, no executável e na interface.",
            "Versão portátil em pasta, sem autoextração.",
        ],
    },
]

_IDIOMAS = ("es", "en", "pt")


def novedades(idioma: str = "es", version: str = "") -> dict:
    """Devuelve la entrada de novedades de `version` (o la más reciente)."""
    if idioma not in _IDIOMAS:
        idioma = "es"
    entrada = None
    for item in NOVEDADES:
        if not version or item["version"] == version:
            entrada = item
            break
    if entrada is None:
        entrada = NOVEDADES[0]
    return {
        "version": entrada["version"],
        "fecha": entrada["fecha"],
        "idioma": idioma,
        "cambios": entry_texto(entrada, idioma),
    }


def entry_texto(entrada: dict, idioma: str) -> list:
    """Lista de cambios de una entrada en el idioma pedido."""
    return list(entrada.get(idioma) or entrada.get("es") or [])
