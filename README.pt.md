<p align="center">
  <img src="assets/portada.png" alt="PDF Split Certificates — um PDF por participante" width="100%">
</p>

<p align="center">
  <a href="https://github.com/samueldedios/SplitPDF/actions/workflows/build.yml"><img src="https://github.com/samueldedios/SplitPDF/actions/workflows/build.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/licen%C3%A7a-GPL--3.0-blue.svg" alt="GPL-3.0">
  <img src="https://img.shields.io/badge/python-3.8%2B-3776AB.svg" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/plataforma-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg" alt="Windows, macOS e Linux">
</p>

<p align="center">
  <a href="README.md">Español</a> ·
  <a href="README.en.md">English</a> ·
  <b>Português</b>
</p>

# PDF Split Certificates

Transforma um PDF com um certificado por página em **um PDF por participante**,
com o nome da pessoa no arquivo e sem espaços nem hífens.

```
Certificado - MARÍA DE LA CRUZ GÓMEZ.pdf   ->   María_de_la_Cruz_Gómez.pdf
```

- **Janela de aplicativo própria** no Windows, macOS e Linux: HTML/CSS/JS
  padrão dentro de uma janela sem abas (motor web do sistema), tudo em uma
  única tela. Se não houver motor compatível, abre no navegador.
- **Salva junto ao PDF original**: por padrão cria `<nome>_separados` na mesma
  pasta do arquivo de entrada.
- **Interface em espanhol, inglês e português**, detectada do sistema e
  alterável no cabeçalho (o registro técnico permanece em espanhol).
- **Boas-vindas e erros explicados**: cada versão nova mostra suas mudanças, e
  as falhas comuns (PDF criptografado, permissões, arquivo danificado…) mostram
  a causa e o que fazer.
- **Sem dependências**: apenas a biblioteca padrão do Python (3.8+). O motor
  PDF é implementado no próprio projeto.
- Também funciona como **programa de linha de comando** e como **biblioteca**.
- Cada PDF gerado é **verificado** ao ser lido novamente (1 página, mesmo texto).

## Para que serve?

Os certificados de um curso ou evento costumam ser criados a partir de um único
modelo no Word, InDesign ou outro programa de design, preenchendo o nome a
partir de uma base de dados (mala direta ou mesclagem de dados). O resultado é
**um único PDF longo**, com um certificado por página. Mas cada participante
precisa **do seu próprio arquivo, com o seu nome**.

Fazer isso à mão —extrair página por página e renomear cada arquivo— é lento e
sujeito a erros quando há dezenas ou centenas de certificados. O **PDF Split
Certificates** automatiza: lê o nome impresso em cada página e salva essa página
como um PDF independente com esse nome. Tudo acontece no seu computador, sem
conexão, sem IA e sem enviar os arquivos para nenhum serviço.

## Baixar

| Plataforma | Arquivo | Requisitos |
|---|---|---|
| Windows (recomendado) | [`PDF-Split_Certificates-portable.zip`](../../releases/latest) — pasta portátil; não se autoextrai, então **quase não dispara avisos de antivírus** | nenhum |
| Windows (arquivo único) | `PDF-Split_Certificates.exe` — mais prático, mas o SmartScreen e alguns antivírus heurísticos podem pedir confirmação | nenhum |
| macOS | `PDF-Split_Certificates-macos-arm64.zip` / `-macos-x64.zip` em **Releases** | nenhum |
| Linux | `PDF-Split_Certificates-linux-x64.tar.gz` em **Releases** | nenhum |
| Qualquer sistema com Python | `pipx install .` → comando `pdf-split-certificates` | Python 3.8+ |

> Os executáveis são publicados em **[Releases](../../releases)**, não na árvore
> do Git. Cada versão inclui um `SHA256SUMS.txt` para verificar o download.
>
> **Por que o ZIP e não o `.exe` solto**: os executáveis de arquivo único do
> PyInstaller se descompactam em `%TEMP%` ao iniciar; esse comportamento é o que
> os antivírus heurísticos (Kaspersky PDM, por exemplo) marcam como suspeito. A
> versão em pasta não se autoextrai. Mais em
> [docs/ejecutables.md](docs/ejecutables.md).

## Como usar

1. **Gere os certificados** a partir do seu modelo com a mesclagem de dados e
   exporte para um único PDF (uma página por pessoa).
2. **Abra o PDF Split Certificates** e clique em **Escolher PDF…**
3. **Clique em Separar certificados.** O programa detecta o nome em cada página
   (frases como «Otorgado a» ou «Certifica que», o texto em destaque ou os
   campos de formulário) e cria um PDF por pessoa.
4. **Clique em Abrir pasta.** Os arquivos ficam junto ao original, em
   `<nome>_separados`; por exemplo, `María_de_la_Cruz_Gómez.pdf`.

Se a detecção automática não acertar, você pode informar a lista de nomes em
ordem, um padrão ou a linha onde está o nome. Com `--vista-previa` você revisa
os nomes antes de criar os arquivos.

Pela linha de comando:

```bash
pdf-split-certificates certificados.pdf
pdf-split-certificates certificados.pdf --vista-previa --debug
pdf-split-certificates certificados.pdf --sin-acentos -o ./saida
pdf-split-certificates a.pdf b.pdf --lista-envio lista.csv
```

## Documentação

| Documento | Conteúdo |
|---|---|
| [docs/manual.md](docs/manual.md) | Manual completo do usuário: opções, detecção de nomes, limites e solução de problemas (espanhol) |
| [docs/arquitectura.md](docs/arquitectura.md) | Módulos, fluxo de dados, motor PDF e decisões de projeto (espanhol) |
| [docs/idiomas.md](docs/idiomas.md) | Como funciona a tradução e como adicionar um idioma (espanhol) |
| [docs/ejecutables.md](docs/ejecutables.md) | Compilar e publicar para Windows, macOS e Linux; assinatura e antivírus (espanhol) |
| [docs/desarrollo.md](docs/desarrollo.md) | Ambiente, testes, lint, compilação e CI (espanhol) |
| [CHANGELOG.md](CHANGELOG.md) | Histórico de versões |
| [historico/](historico/README.md) | Código congelado das versões 2.0 – 3.1 (pacote original na release de cada versão) |
| [LEEME.txt](LEEME.txt) | Guia de uma página que acompanha o executável (espanhol) |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Como propor mudanças e relatar falhas (espanhol) |

## Interface gráfica (janela própria)

```bash
pdf-split-certificates                       # janela própria (ou navegador se não houver motor)
pdf-split-certificates --navegador           # forçar o navegador
pdf-split-certificates --tamano 1280x800     # tamanho da janela
pdf-split-certificates --sin-navegador       # só servidor, mostra o endereço
```

- **Diálogo nativo** para escolher vários PDFs (caminhos reais, Windows/macOS/Linux).
- Se você arrastar PDFs no navegador, eles são enviados e baixados em ZIP.
- Opções: separador, maiúsculas, prefixo/sufixo, páginas, sem acentos,
  verificação e detecção avançada (regex ou número da linha).
- **Progresso ao vivo** (Server-Sent Events) e registro do que acontece.
- Download individual, **ZIP** (modo navegador), **CSV** de registro e botão
  **Abrir pasta** com os arquivos já salvos junto ao original.

Segurança: escuta apenas em `127.0.0.1`, exige um **token aleatório** por sessão
(vai na URL que é aberta), valida o `Host` contra *DNS rebinding*, não serve
arquivos fora da pasta de trabalho e apaga a pasta ao fechar. Não acessa a
internet nem carrega recursos externos (funciona sem conexão).

### Como escolhe o nome

1. `--nombres lista.txt` (um nome por página).
2. `--patron "regex"` (grupo 1).
3. `--linea N`.
4. Automático: frases-chave («Otorgado a», «Certifica que»…), o maior texto da
   página, descarte de cargos/instituições/datas e de tratamentos (Rev., Pr.,
   Ps., Dr., Ing.…); lê campos de formulário e camadas de texto invisíveis.

## API de biblioteca

```python
from separador import Opciones, separar_pdf

resultado = separar_pdf(
    "certificados.pdf",
    Opciones(salida="saida/", sin_acentos=True, mayusculas="titulo"),
    progreso=None,                          # None = silencioso
    al_pagina=lambda n, total, archivo: print(n, total, archivo),
)
print(resultado.paginas, resultado.sin_nombre)
for pagina, nombre, archivo, metodo in resultado.registro:
    print(archivo)
```

`separar_pdf` não imprime se `progreso=None`, não abre janelas e não depende de
argparse. Opções inválidas lançam `ValueError`; um PDF ilegível lança `PDFError`
(e `PDFCifrado` se estiver protegido).

## Arquitetura (resumo)

```
pdf_split_certificates.py      ponto de entrada (arrastar e soltar)
separador/
├── cli.py                   argumentos, console, lançador da interface web
├── servicio.py              núcleo: Opciones, Resultado, separar_pdf
├── deteccion.py             nome do participante
├── nombres.py               nome de arquivo seguro/portátil e deduplicação
├── escritorio.py            janela do aplicativo (motor web do sistema)
├── dialogos.py              diálogos nativos para escolher PDFs e pastas
├── web/                     interface gráfica local (sem dependências)
└── pdf/                     motor PDF (somente biblioteca padrão)
```

As dependências vão em uma só direção: `cli → servicio → {deteccion, nombres,
plataforma, pdf.*}` e `cli → web → servicio`. Nenhum módulo de domínio imprime,
abre janelas ou lê argumentos. O detalhe está em
[docs/arquitectura.md](docs/arquitectura.md).

## Desenvolvimento

```bash
python -m pip install -e ".[dev]"     # ruff (lint) e pytest (opcional)
ruff check .                          # análise estática
python -m unittest discover -s tests  # API + interface web
python tests/run_tests.py             # 727 verificações (unitárias + e2e)
python build.py                       # compila o executável deste sistema
```

Veja [docs/desarrollo.md](docs/desarrollo.md) para o fluxo completo e a matriz
de CI.

## Licença

Este projeto é distribuído sob a **GNU General Public License v3.0 ou
posterior** (GPL-3.0-or-later). Você pode usar, estudar, modificar e
redistribuir desde que as obras derivadas sejam distribuídas sob a mesma licença
e os avisos de copyright sejam mantidos.

Veja o texto completo em [LICENSE](LICENSE).

```
PDF Split Certificates
Copyright (C) 2026 samueldedios

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.
```

## Créditos

Desenvolvido por [@samueldedios](https://github.com/samueldedios). O motor PDF é
próprio e não usa bibliotecas de terceiros; a interface web não usa frameworks
nem CDN.
