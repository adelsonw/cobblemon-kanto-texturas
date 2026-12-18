#!/usr/bin/env python3
"""Gera o zip do pacote de texturas de forma determinística.

Mesmo conteúdo -> mesmo zip, byte a byte -> mesmo sha1.
Isso importa porque o cliente do Minecraft guarda o pacote pelo hash:
hash igual ao já baixado = não baixa de novo. Se o zip mudar de hash
sem textura nova (data dos arquivos, ordem, metadado), todo jogador
baixa e reaplica o pacote à toa.

Uso:
    python tools/gerar_zip_texturas.py [pasta_do_pacote] [zip_de_saida]

Padrão: resourcepacks/otp_criaturas_custom -> resourcepacks/otp_criaturas_custom.zip
Imprime o sha1 para colar em resource-pack-sha1 do server/server.properties.

Procedimento completo (só quando a textura mudar de verdade):
1. Rodar este script e anotar o sha1.
2. Se o sha1 for igual ao atual, NÃO fazer nada: não enviar zip novo,
   não trocar link nem hash. O cliente já tem o pacote guardado.
3. Se mudou: enviar o zip para o repo público adelsonw/cobblemon-kanto-texturas,
   trocar o código do commit no link resource-pack e o resource-pack-sha1
   no server/server.properties, juntos, num envio só.
4. Nunca trocar o resource-pack-id: ele identifica o pacote no cliente.
"""
import hashlib
import json
import os
import sys
import zipfile

# Data fixa para todos os arquivos dentro do zip (1980-01-01, mínimo do formato).
DATA_FIXA = (1980, 1, 1, 0, 0, 0)

# Arquivos de texto entram no zip sempre com quebra de linha LF.
# Sem isso, a mesma textura gerada no Windows (CRLF, como o Git entrega
# os JSON) e no Linux (LF) vira zip diferente e sha1 diferente, mesmo
# com o conteúdo igual -- foi o que parou o programa de subir em 16/12/2026.
EXTENSOES_TEXTO = (".json", ".mcmeta", ".txt", ".properties", ".lang")

# Lixo que o sistema cria na pasta (Windows/macOS) nao entra no zip:
# um Thumbs.db ou desktop.ini a mais muda o sha1 sem textura nova e
# todo jogador baixa/reaplica o pacote a toa.
IGNORAR = {"thumbs.db", "desktop.ini", ".ds_store"}
IGNORAR_SUFIXO = (".bak", ".tmp", "~")


def _texturas_citadas(valor):
    """Coleta os caminhos de textura citados num resolver (texto ou frames)."""
    achadas = []
    if isinstance(valor, str):
        achadas.append(valor)
    elif isinstance(valor, dict):
        for quadro in valor.get("frames", []):
            achadas.extend(_texturas_citadas(quadro))
    return achadas


def conferir(pasta, arquivos):
    """Trava contra zip sem textura (foi o que aconteceu em 16/12/2026:
    o zip publicado tinha modelo e resolver dos customs novos, mas faltavam
    os PNGs, e eles apareceram sem textura no jogo).

    Confere cada resolver: o modelo citado precisa existir no pacote e cada
    textura citada precisa existir no pacote. Exceção: texturas *_alpha.png
    vêm de dentro do próprio Cobblemon, não do nosso pacote.
    Devolve a lista do que falta (vazia = tudo certo).
    """
    presentes = {relativo for relativo, _ in arquivos}
    modelos = {os.path.basename(r) for r in presentes if r.endswith(".geo.json")}
    faltando = []
    for relativo, caminho in arquivos:
        if "/resolvers/" not in relativo or not relativo.endswith(".json"):
            continue
        with open(caminho, encoding="utf-8") as f:
            resolver = json.load(f)
        for variacao in resolver.get("variations", []):
            modelo = variacao.get("model", "")
            nome_modelo = modelo.split(":", 1)[-1] + ".json"
            # Sem "model": usa o modelo do resolver oficial do Cobblemon (variacoes ultra, order 9).
            if modelo and nome_modelo not in modelos:
                faltando.append(f"{relativo}: modelo {modelo} não está no pacote")
            citadas = _texturas_citadas(variacao.get("texture"))
            for camada in variacao.get("layers", []):
                citadas.extend(_texturas_citadas(camada.get("texture")))
            for citada in citadas:
                if citada.endswith("_alpha.png"):
                    continue  # vem do Cobblemon, não do nosso pacote
                namespace, _, caminho_textura = citada.partition(":")
                esperado = f"assets/{namespace}/{caminho_textura}"
                if esperado not in presentes:
                    faltando.append(f"{relativo}: textura {citada} não está no pacote")
    # Modelos de item (baú de quest, backpacks): a textura citada precisa existir.
    for relativo, caminho in arquivos:
        if not (relativo.startswith("assets/otp/models/item/")
                and relativo.endswith(".json")):
            continue
        with open(caminho, encoding="utf-8") as f:
            modelo_item = json.load(f)
        for citada in modelo_item.get("textures", {}).values():
            namespace, _, caminho_textura = citada.partition(":")
            esperado = f"assets/{namespace}/textures/{caminho_textura}.png"
            if esperado not in presentes:
                faltando.append(f"{relativo}: textura {citada} não está no pacote")
    return faltando


def gerar(pasta, saida):
    arquivos = []
    for raiz, pastas, nomes in os.walk(pasta):
        pastas.sort()
        for nome in sorted(nomes):
            if nome.lower() in IGNORAR or nome.lower().endswith(IGNORAR_SUFIXO):
                continue
            caminho = os.path.join(raiz, nome)
            relativo = os.path.relpath(caminho, pasta).replace(os.sep, "/")
            arquivos.append((relativo, caminho))
    arquivos.sort(key=lambda item: item[0])

    faltando = conferir(pasta, arquivos)
    if faltando:
        for linha in faltando:
            print(f"FALTA: {linha}")
        raise SystemExit(
            "Zip NÃO gerado: falta arquivo citado acima. "
            "Confira se os PNGs estão na pasta do pacote antes de enviar.")

    with zipfile.ZipFile(saida, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for relativo, caminho in arquivos:
            info = zipfile.ZipInfo(relativo, date_time=DATA_FIXA)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            with open(caminho, "rb") as f:
                dados = f.read()
            if relativo.lower().endswith(EXTENSOES_TEXTO):
                if dados.startswith(b"\xef\xbb\xbf"):  # BOM do Windows
                    dados = dados[3:]
                dados = dados.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
            z.writestr(info, dados)

    sha1 = hashlib.sha1()
    with open(saida, "rb") as f:
        for bloco in iter(lambda: f.read(65536), b""):
            sha1.update(bloco)
    return sha1.hexdigest(), len(arquivos)


def main():
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    pasta = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        base, "resourcepacks", "otp_criaturas_custom")
    saida = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        base, "resourcepacks", "otp_criaturas_custom.zip")
    if not os.path.isdir(pasta):
        print(f"Pasta do pacote não encontrada: {pasta}")
        return 1
    sha1, total = gerar(pasta, saida)
    print(f"{saida}: {total} arquivos")
    print(f"resource-pack-sha1={sha1}")
    print("Se esse sha1 já é o do server.properties, não envie nada.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
