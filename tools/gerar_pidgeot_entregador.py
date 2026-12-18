"""Pidgeot entregador: ORIGINAL + camiseta e bone dos Correios.

Pedido do artu (18/12/2026, previa aprovada): Pidgeot original com
camiseta azul de entregador (detalhes amarelos, envelope no peito) e
bone de verdade (copa azul, aba amarela projetada, botao amarelo;
cubos extras presos ao osso da cabeca, UV dedicado livre 160,0).
Asas, cauda, crista, pes e bico ficam originais. Animacao e poser
originais; shiny usa a mesma camiseta.

Uso (na pasta cobblemon-kanto):
    python tools/gerar_pidgeot_entregador.py
Le modelo+textura originais do jar do Cobblemon (server/mods/, ou
OTP_COBBLEMON_JAR) e escreve textura, modelo e resolver do aspect
"entregador" no pacote resourcepacks/otp_criaturas_custom.
Depois: python tools/gerar_zip_texturas.py e o procedimento do
cabecalho dele (zip no repo publico + link/sha1 juntos).
"""
import copy, glob, io, json, os, zipfile
from pathlib import Path
from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
PASTA = "0018_pidgeot"
TEX = f"assets/cobblemon/textures/pokemon/{PASTA}/pidgeot.png"
GEO = f"assets/cobblemon/bedrock/pokemon/models/{PASTA}/pidgeot.geo.json"
PACOTE = RAIZ / "resourcepacks/otp_criaturas_custom"

AMARELO = [(0.1,(150,92,0)),(0.35,(224,156,0)),(0.55,(255,196,0)),(0.75,(255,214,40)),(0.95,(255,244,170))]
AZUL = [(0.1,(0,26,61)),(0.35,(0,52,110)),(0.55,(0,82,160)),(0.75,(0,114,206)),(0.95,(150,205,245))]
AZUL_ESCURO=(0,52,110,255); AZUL_MEDIO=(0,82,160,255); AZUL_CLARO=(140,200,245,255)
AMARELO_VIVO=(255,205,0,255); BRANCO=(255,255,255,255)

def rampa(r,t):
    t=max(0,min(1,t))
    for (t0,c0),(t1,c1) in zip(r,r[1:]):
        if t<=t1:
            f=0 if t1==t0 else (t-t0)/(t1-t0)
            return tuple(round(c0[i]+(c1[i]-c0[i])*f) for i in range(3))
    return r[-1][1]

def pintar(im, box, ramp, faixa=(0.25,1.0)):
    """Recolore um retângulo UV mantendo sombreamento; só pixels opacos."""
    px=im.load(); x0,y0,x1,y1=box
    for y in range(y0,y1+1):
        for x in range(x0,x1+1):
            r,g,b,a=px[x,y]
            if a==0: continue
            br=(0.299*r+0.587*g+0.114*b)/255
            px[x,y]=rampa(ramp,faixa[0]+br*(faixa[1]-faixa[0]))+(a,)

def solido(im, box, cor):
    px=im.load(); x0,y0,x1,y1=box
    for y in range(y0,y1+1):
        for x in range(x0,x1+1):
            if px[x,y][3]: px[x,y]=cor

def gerar_textura(orig):
    im=orig.copy()
    # --- CAMISETA: chest (uv 0,32 size 11x12x10) + torso (uv 0,54 size 9x12x10)
    pintar(im,(0,32,41,53),AZUL,(0.28,0.92))  # chest inteiro: camiseta azul
    pintar(im,(0,54,37,75),AZUL,(0.28,0.92))  # torso inteiro: camiseta azul
    # gola amarela: topo do peito (face de cima do chest = frente da barriga)
    pintar(im,(0,76,35,90),AZUL,(0.28,0.92))  # neck: peito da camiseta azul de frente
    solido(im,(0,85,35,85),AMARELO_VIVO)   # gola amarela da camiseta
    # barra amarela embaixo da camiseta (torso: frente e laterais/costas)
    solido(im,(10,62,18,63),AMARELO_VIVO)  # frente
    solido(im,(0,73,37,75),AMARELO_VIVO)   # laterais/costas, linhas de baixo
    # listra amarela de manga onde a asa sai (laterais do chest)
    solido(im,(0,42,9,43),AMARELO_VIVO)
    solido(im,(21,42,30,43),AMARELO_VIVO)
    # envelope no peito (face de cima do chest, x10..20 y32..41)
    ex,ey,ew,eh=10,86,7,4  # face norte do neck = peito de frente
    for yy in range(ey,ey+eh):
        for xx in range(ex,ex+ew):
            borda = xx in (ex,ex+ew-1) or yy in (ey,ey+eh-1)
            im.putpixel((xx,yy),AMARELO_VIVO if borda else BRANCO)
    for linha,larg in enumerate((5,3)):
        for xx in range(ex+1+linha,ex+1+linha+larg):
            im.putpixel((xx,ey+1+linha),AZUL_CLARO)
    im.putpixel((ex+ew-2,ey+1),AMARELO_VIVO)  # selo
    # --- BONÉ: head (uv 70,96 size 7x6x8)
    pintar(im,(78,96,84,103),AZUL)       # copa (topo da cabeça)
    pintar(im,(85,96,91,103),AZUL)       # parte de baixo do cubo, por segurança
    solido(im,(80,96,81,103),AMARELO_VIVO)  # faixa amarela no meio da copa
    solido(im,(80,99,81,100),AZUL_ESCURO)   # botão do boné
    # laterais/frente/costas: duas linhas de copa azul + faixa amarela
    for x0,x1 in [(70,77),(78,84),(85,92),(93,99)]:
        pintar(im,(x0,104,x1,105),AZUL)
        solido(im,(x0,106,x1,106),AMARELO_VIVO)
    # aba amarela pintada na frente (face norte x78..84): linhas do topo
    solido(im,(77,104,85,106),AMARELO_VIVO)
    solido(im,(77,107,85,107),AZUL_ESCURO)
    # --- PECA DO BONE (cubos extras no modelo, UV dedicado livre)
    # copa: uv 160,0 size 9x2x7 -> caixa UV 32x9
    for yy in range(0,9):
        for xx in range(160,192):
            im.putpixel((xx,yy),AZUL_MEDIO)
    for yy in range(0,7):  # faixa amarela no topo da copa
        im.putpixel((171,yy),AMARELO_VIVO); im.putpixel((172,yy),AMARELO_VIVO)
    for xx in range(167,176):  # faixa amarela na frente da copa
        im.putpixel((xx,8),AMARELO_VIVO)
    # aba: uv 160,16 size 9x1x6 -> caixa UV 30x7, amarela com borda azul
    for yy in range(16,23):
        for xx in range(160,190):
            im.putpixel((xx,yy),AMARELO_VIVO)
    for xx in range(166,175):
        im.putpixel((xx,22),AZUL_ESCURO)
    # botao: uv 160,32 size 2x1x2 -> caixa UV 8x3
    for yy in range(32,35):
        for xx in range(160,168):
            im.putpixel((xx,yy),AMARELO_VIVO)
    return im

def modelo_com_bone(modelo):
    """Copia do modelo original + bone do bone (copa/aba/botao), preso a cabeca."""
    novo=copy.deepcopy(modelo)
    bones=novo['minecraft:geometry'][0]['bones']
    bones.append({
        'name':'correio_bone','parent':'head_angle','pivot':[0,15.22581,-7.37034],
        'cubes':[
            {'origin':[-4.5,19.05,-11.7],'size':[9,2,7],'uv':[160,0]},      # copa
            {'origin':[-4.5,18.35,-17.0],'size':[9,1,6],'uv':[160,16]},     # aba
            {'origin':[-1,21.05,-9.2],'size':[2,1,2],'uv':[160,32]},      # botao
        ]})
    return novo


def main():
    jar_env = os.environ.get("OTP_COBBLEMON_JAR")
    jars = [jar_env] if jar_env else sorted(
        glob.glob(str(RAIZ / "server" / "mods" / "Cobblemon-*.jar")))
    if not jars:
        jars = sorted(str(j) for j in (RAIZ / "mods-nossos").rglob("Cobblemon-fabric-*.jar"))
    if not jars:
        raise SystemExit("JAR do Cobblemon nao encontrado em server/mods/")
    with zipfile.ZipFile(jars[0]) as z:
        orig = Image.open(io.BytesIO(z.read(TEX))).convert("RGBA")
        modelo = json.loads(z.read(GEO))
    tex = gerar_textura(orig)
    novo = modelo_com_bone(modelo)
    novo["minecraft:geometry"][0]["description"]["identifier"] = "geometry.pidgeot_entregador"
    destino_tex = PACOTE / f"assets/cobblemon/textures/pokemon/{PASTA}/pidgeot_entregador.png"
    destino_geo = PACOTE / f"assets/cobblemon/bedrock/pokemon/models/{PASTA}/pidgeot_entregador.geo.json"
    destino_res = PACOTE / f"assets/cobblemon/bedrock/pokemon/resolvers/{PASTA}/1_pidgeot_entregador.json"
    for d in (destino_tex, destino_geo, destino_res):
        d.parent.mkdir(parents=True, exist_ok=True)
    tex.save(destino_tex)
    destino_geo.write_text(json.dumps(novo, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    textura = f"cobblemon:textures/pokemon/{PASTA}/pidgeot_entregador.png"
    alpha = [{"emissive": True, "name": "alpha_eyes",
              "texture": f"cobblemon:textures/pokemon/{PASTA}/pidgeot_alpha.png"}]
    def variacao(aspects, layers):
        return {"aspects": aspects, "model": "cobblemon:pidgeot_entregador.geo",
                "poser": "cobblemon:pidgeot", "texture": textura, "layers": layers}
    resolver = {"order": 1, "species": "cobblemon:pidgeot", "variations": [
        variacao(["entregador"], []),
        variacao(["entregador", "shiny"], []),
        variacao(["entregador", "alpha_eyes"], alpha),
        variacao(["entregador", "shiny", "alpha_eyes"], alpha),
    ]}
    destino_res.write_text(json.dumps(resolver, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("Pidgeot entregador gerado: textura, modelo com bone e resolver (aspect entregador).")

if __name__ == "__main__":
    main()
