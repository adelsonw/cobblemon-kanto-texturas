"""Arcanine carteiro: ORIGINAL + colete azul/amarelo e boné dos Correios.

Pedido do artu (18/12/2026, prévia aprovada): Arcanine original com
colete azul de carteiro (detalhes amarelos, envelope nas laterais e
lapelas emoldurando a juba do peito) e boné de verdade (copa azul,
aba amarela projetada, botão amarelo; cubos extras presos ao osso da
cabeça, UV dedicado livre 176,0). Juba, patas, cauda e focinho ficam
originais. Animação e poser originais; shiny usa o mesmo colete.

Uso (na pasta cobblemon-kanto):
    python tools/gerar_arcanine_carteiro.py
Lê modelo+textura originais do jar do Cobblemon (server/mods/, ou
OTP_COBBLEMON_JAR) e escreve textura, modelo e resolver do aspect
"carteiro" no pacote resourcepacks/otp_criaturas_custom.
Depois: python tools/gerar_zip_texturas.py e o procedimento do
cabeçalho dele (zip no repo público + link/sha1 juntos).
"""
import copy, glob, io, json, os, zipfile
from pathlib import Path
from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
PASTA = "0059_arcanine"
TEX = f"assets/cobblemon/textures/pokemon/{PASTA}/arcanine.png"
GEO = f"assets/cobblemon/bedrock/pokemon/models/{PASTA}/arcanine.geo.json"
PACOTE = RAIZ / "resourcepacks/otp_criaturas_custom"

AZUL=[(0.08,(0,22,55)),(0.32,(0,48,105)),(0.55,(0,82,160)),(0.78,(0,116,210)),(0.96,(145,205,245))]
AZUL_ESCURO=(0,48,105,255); AZUL_MEDIO=(0,82,160,255); AZUL_CLARO=(140,200,245,255)
AMARELO=(255,205,0,255); BRANCO=(255,255,255,255)

def rampa(r,t):
    t=max(0,min(1,t))
    for (t0,c0),(t1,c1) in zip(r,r[1:]):
        if t<=t1:
            f=0 if t1==t0 else (t-t0)/(t1-t0)
            return tuple(round(c0[i]+(c1[i]-c0[i])*f) for i in range(3))
    return r[-1][1]

def pintar(im,box,ramp=AZUL,faixa=(0.25,0.95)):
    px=im.load(); x0,y0,x1,y1=box
    for y in range(y0,y1+1):
        for x in range(x0,x1+1):
            r,g,b,a=px[x,y]
            if a==0: continue
            br=(0.299*r+0.587*g+0.114*b)/255
            px[x,y]=rampa(ramp,faixa[0]+br*(faixa[1]-faixa[0]))+(a,)

def solido(im,box,cor):
    px=im.load(); x0,y0,x1,y1=box
    for y in range(y0,y1+1):
        for x in range(x0,x1+1):
            if px[x,y][3]: px[x,y]=cor

def envelope(im,ex,ey,ew=9,eh=6):
    for yy in range(ey,ey+eh):
        for xx in range(ex,ex+ew):
            borda=xx in (ex,ex+ew-1) or yy in (ey,ey+eh-1)
            im.putpixel((xx,yy),AMARELO if borda else BRANCO)
    for linha,larg in enumerate((7,5,3,1)):
        if ey+1+linha<ey+eh-1:
            for xx in range(ex+1+linha,ex+1+linha+larg):
                im.putpixel((xx,ey+1+linha),AZUL_CLARO)
    im.putpixel((ex+ew-2,ey+1),AMARELO)

def gerar_textura(orig):
    im=orig.copy()
    # Colete/camiseta pintado nos cubos do tronco. Juba do peito continua creme,
    # emoldurada pelo azul; patas, cauda, juba da cabeça e focinho originais.
    pintar(im,(0,31,51,56))      # upper_torso inteiro
    pintar(im,(39,16,90,41))     # torso inteiro
    # Gola e barra amarelas nas faces laterais/frente/costas do upper_torso.
    for x0,x1 in [(0,12),(13,25),(26,38),(39,51)]:
        solido(im,(x0,44,x1,45),AMARELO)  # gola
        solido(im,(x0,54,x1,56),AMARELO)  # barra
    # Gola/barra do torso.
    for x0,x1 in [(39,53),(54,64),(65,79),(80,90)]:
        solido(im,(x0,31,x1,32),AMARELO)
        solido(im,(x0,39,x1,41),AMARELO)
    # Listra amarela no dorso (topos dos dois cubos).
    solido(im,(18,31,20,43),AMARELO)
    solido(im,(58,16,60,30),AMARELO)
    # Envelope dos dois lados do colete (faces oeste/leste do upper_torso).
    envelope(im,2,47,9,6)
    envelope(im,28,47,9,6)
    # UV dedicado das peças extras, numa área livre à direita da textura.
    # Boné: copa uv176,0 size12x3x10; aba uv176,16 size11x1x7; botão uv176,32.
    for yy in range(0,13):
        for xx in range(176,220): im.putpixel((xx,yy),AZUL_MEDIO)
    for yy in range(0,10):  # faixa amarela central no topo da copa
        im.putpixel((187,yy),AMARELO); im.putpixel((188,yy),AMARELO)
    for xx in range(186,198): im.putpixel((xx,12),AMARELO)  # faixa frontal
    for yy in range(16,24):
        for xx in range(176,212): im.putpixel((xx,yy),AMARELO)
    for xx in range(183,194): im.putpixel((xx,23),AZUL_ESCURO)
    for yy in range(32,36):
        for xx in range(176,186): im.putpixel((xx,yy),AMARELO)
    # Lapelas do colete: uv176,40 size3x11x1 (caixa 8x12), azul com borda amarela.
    for yy in range(40,52):
        for xx in range(176,184): im.putpixel((xx,yy),AZUL_MEDIO)
    for yy in range(40,52):
        im.putpixel((176,yy),AMARELO); im.putpixel((183,yy),AMARELO)
    solido(im,(176,40,183,41),AMARELO); solido(im,(176,50,183,51),AMARELO)
    # Envelope-patch no peito: uv176,56 size5x4x1, face da frente em x177..181,y57..60.
    for yy in range(56,61):
        for xx in range(176,188): im.putpixel((xx,yy),AMARELO)
    envelope(im,177,57,5,4)
    return im

def modelo_com_acessorios(modelo):
    novo=copy.deepcopy(modelo)
    bones=novo['minecraft:geometry'][0]['bones']
    # Boné como peça de verdade, preso à cabeça, acima da juba.
    bones.append({'name':'correio_bone','parent':'head','pivot':[0,34,-9.75],'cubes':[
        {'origin':[-6,36.8,-15.5],'size':[12,3,10],'uv':[176,0]},       # copa
        {'origin':[-5.5,36.1,-21.5],'size':[11,1,7],'uv':[176,16]},     # aba
        {'origin':[-1,39.8,-11.5],'size':[2,1,2],'uv':[176,32]},        # botão
    ]})
    # Lapelas finas do colete emoldurando a juba do peito.
    bones.append({'name':'correio_colete','parent':'upper_torso','pivot':[0,21,-1],'cubes':[
        {'origin':[3.8,10.2,-17.0],'size':[3,11,1],'uv':[176,40]},
        {'origin':[-6.8,10.2,-17.0],'size':[3,11,1],'uv':[176,40]},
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
    novo = modelo_com_acessorios(modelo)
    novo["minecraft:geometry"][0]["description"]["identifier"] = "geometry.arcanine_carteiro"
    destino_tex = PACOTE / f"assets/cobblemon/textures/pokemon/{PASTA}/arcanine_carteiro.png"
    destino_geo = PACOTE / f"assets/cobblemon/bedrock/pokemon/models/{PASTA}/arcanine_carteiro.geo.json"
    destino_res = PACOTE / f"assets/cobblemon/bedrock/pokemon/resolvers/{PASTA}/1_arcanine_carteiro.json"
    for d in (destino_tex, destino_geo, destino_res):
        d.parent.mkdir(parents=True, exist_ok=True)
    tex.save(destino_tex)
    destino_geo.write_text(json.dumps(novo, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    textura = f"cobblemon:textures/pokemon/{PASTA}/arcanine_carteiro.png"
    alpha = [{"emissive": True, "name": "alpha_eyes",
              "texture": f"cobblemon:textures/pokemon/{PASTA}/arcanine_alpha.png"}]
    def variacao(aspects, layers):
        return {"aspects": aspects, "model": "cobblemon:arcanine_carteiro.geo",
                "poser": "cobblemon:arcanine", "texture": textura, "layers": layers}
    resolver = {"order": 1, "species": "cobblemon:arcanine", "variations": [
        variacao(["carteiro"], []),
        variacao(["carteiro", "shiny"], []),
        variacao(["carteiro", "alpha_eyes"], alpha),
        variacao(["carteiro", "shiny", "alpha_eyes"], alpha),
    ]}
    destino_res.write_text(json.dumps(resolver, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("Arcanine carteiro gerado: textura, modelo com bone/colete e resolver (aspect carteiro).")

if __name__ == "__main__":
    main()
