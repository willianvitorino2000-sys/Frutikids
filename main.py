import os
import random
import pygame

pygame.init()
try:
    pygame.mixer.init()
    som_ok = True
except pygame.error:
    som_ok = False

LARGURA, ALTURA = 1266, 658
FPS = 60
META_PONTOS = 15
TEMPO_FEEDBACK = FPS * 4
VOLUME_MUSICA = 0.3

COR_FUNDO = (0, 162, 255)
COR_TEXTO = (255, 255, 255)
COR_SOMBRA = (0, 75, 130)

BOTAO_INICIO = pygame.Rect(530, 420, 200, 80)
BOTAO_VITORIA = pygame.Rect(530, 400, 200, 80)
BOTAO_DERROTA = pygame.Rect(530, 350, 200, 80)
DEBUG_HITBOX = False  # Deixa True apenas para alinhar o retângulo com o botão da arte

tela = pygame.display.set_mode((LARGURA, ALTURA))
pygame.display.set_caption("FrutiKids - ODS Alimentação Saudável")
clock = pygame.time.Clock()

fonte_hud = pygame.font.SysFont("arial", 28, bold=True)
fonte_aviso = pygame.font.SysFont("arial", 21, bold=True)
fonte_sub = pygame.font.SysFont("arial", 17)
fonte_resumo = pygame.font.SysFont("arial", 18, bold=True)


def set_cursor(tipo):
    try:
        pygame.mouse.set_cursor(tipo)
    except pygame.error:
        pass


def texto_com_sombra(texto, fonte, cor=COR_TEXTO, sombra=COR_SOMBRA, offset=2):
    base = fonte.render(texto, True, cor)
    sombra_surf = fonte.render(texto, True, sombra)
    surf = pygame.Surface((base.get_width() + offset, base.get_height() + offset), pygame.SRCALPHA)
    surf.blit(sombra_surf, (offset, offset))
    surf.blit(base, (0, 0))
    return surf


def listar_assets(subpasta):
    pasta = os.path.join("assets", subpasta)
    if not os.path.isdir(pasta):
        return []
    return [os.path.join(subpasta, f) for f in sorted(os.listdir(pasta)) if f.lower().endswith(".png")]


def carregar_img(nome, fallback=None):
    for item in (nome, fallback):
        if item:
            caminho = os.path.join("assets", item)
            if os.path.exists(caminho):
                return pygame.image.load(caminho)
    raise FileNotFoundError(f"Não achei {nome} em assets/")


def carregar_som(nome, vol=0.5):
    if not som_ok:
        return None
    pastas = [os.path.join("assets", "sounds"), os.path.join("assets", "audio"), "assets"]
    for pasta in pastas:
        if not os.path.isdir(pasta):
            continue
        for ext in (".wav", ".ogg", ".mp3"):
            caminho = os.path.join(pasta, nome + ext)
            if os.path.exists(caminho):
                try:
                    s = pygame.mixer.Sound(caminho)
                    s.set_volume(vol)
                    return s
                except pygame.error:
                    pass
    return None


def tocar_musica():
    if not som_ok:
        return
    pastas = [
        os.path.join("assets", "music"),
        os.path.join("assets", "musicas"),
        os.path.join("assets", "sounds"),
        os.path.join("assets", "audio"),
        "assets",
        ".",
    ]
    for pasta in pastas:
        if not os.path.isdir(pasta):
            continue
        for arq in sorted(os.listdir(pasta)):
            if arq.lower().endswith((".mp3", ".ogg", ".wav")):
                try:
                    pygame.mixer.music.load(os.path.join(pasta, arq))
                    pygame.mixer.music.set_volume(VOLUME_MUSICA)
                    pygame.mixer.music.play(-1)
                    return
                except pygame.error:
                    pass


imgs_saudaveis = listar_assets("healthy")
imgs_junk = listar_assets("junk")

bg_inicio = pygame.transform.scale(carregar_img("fundo_inicio.png", "Fundo_inicio.png"), (LARGURA, ALTURA))
bg_derrota = pygame.transform.scale(carregar_img("tela_derrota.png"), (LARGURA, ALTURA))
bg_vitoria = pygame.transform.scale(carregar_img("tela_vitoria.png"), (LARGURA, ALTURA))

som_acerto = carregar_som("acerto", 0.5)
som_erro = carregar_som("erro", 0.5)
som_clique = carregar_som("clique", 0.35)
mutado = False


def toggle_mudo():
    global mutado
    if not som_ok:
        return
    mutado = not mutado
    try:
        pygame.mixer.music.set_volume(0.0 if mutado else VOLUME_MUSICA)
    except pygame.error:
        pass
    for s, v in ((som_acerto, 0.5), (som_erro, 0.5), (som_clique, 0.35)):
        if s:
            s.set_volume(0.0 if mutado else v)


def play_sfx(som):
    if som and som_ok and not mutado:
        try:
            som.play()
        except pygame.error:
            pass


def mouse_sobre_botao(rect, mouse_pos, margem_x=18, margem_y=14):
    return rect.inflate(margem_x, margem_y).collidepoint(mouse_pos)


def ajustar_hitbox_evento(ev, rect, nome_constante):
    global DEBUG_HITBOX
    if ev.type != pygame.KEYDOWN:
        return False
    if ev.key == pygame.K_F2:
        DEBUG_HITBOX = not DEBUG_HITBOX
        print(f"DEBUG_HITBOX = {DEBUG_HITBOX}")
        return True
    if not DEBUG_HITBOX:
        return False

    passo = 4
    if ev.key == pygame.K_DOWN:
        rect.y += passo
    elif ev.key == pygame.K_UP:
        rect.y -= passo
    elif ev.key == pygame.K_RIGHT:
        rect.x += passo
    elif ev.key == pygame.K_LEFT:
        rect.x -= passo
    elif ev.key == pygame.K_LEFTBRACKET:
        rect.h = max(16, rect.h - passo)
    elif ev.key == pygame.K_RIGHTBRACKET:
        rect.h += passo
    elif ev.key == pygame.K_MINUS:
        rect.w = max(24, rect.w - passo)
    elif ev.key == pygame.K_EQUALS:
        rect.w += passo
    else:
        return False

    print(f"{nome_constante} = pygame.Rect{tuple(rect)}")
    return True


class Food(pygame.sprite.Sprite):
    def __init__(self, caminho_rel, saudavel, pontos=0):
        super().__init__()
        self.caminho_rel = caminho_rel
        img = pygame.image.load(os.path.join("assets", caminho_rel))
        self.image = pygame.transform.scale(img, (100, 100))
        self.rect = self.image.get_rect()
        self.rect.x = random.randint(0, LARGURA - self.rect.width)
        self.rect.y = -60
        self.velocidade = random.randint(2, 4) + (pontos // 3)
        self.saudavel = saudavel

    def update(self):
        self.rect.y += self.velocidade
        if self.rect.top > ALTURA:
            self.kill()


DICAS = [
    "Dica: frutas, legumes e água ajudam na energia do dia a dia.",
    "Dica: ultraprocessados ficam melhor só de vez em quando.",
    "Dica: variar as cores do prato ajuda a crescer forte.",
]


def mensagem_comida(caminho_rel, saudavel):
    nome = os.path.basename(caminho_rel).lower()
    if saudavel:
        if "maca" in nome or "apple" in nome:
            return "Boa escolha! Maçã!", "Fonte de fibras e vitaminas para o dia."
        if "banana" in nome:
            return "Mandou bem! Banana!", "Energia rápida para brincar e estudar."
        if "laranja" in nome or "orange" in nome:
            return "Show! Laranja!", "Vitamina C para fortalecer a imunidade."
        return "Escolha saudável!", "Comida de verdade dá mais energia."

    if "refri" in nome or "soda" in nome or "cola" in nome:
        return "Opa! Refrigerante tem muito açúcar.", "Não mata a sede como água."
    if "burger" in nome or "hamburguer" in nome or "batata" in nome or "fries" in nome:
        return "Cuidado com o excesso!", "Lanches pesados cansam mais rápido."
    return "Esse pesa mais na energia!", "Melhor deixar para ocasiões especiais."


def desenhar_aviso(titulo, subtitulo, cor_destaque):
    y = 14
    t1 = texto_com_sombra(titulo, fonte_aviso, COR_TEXTO, COR_SOMBRA)
    t2 = texto_com_sombra(subtitulo, fonte_sub, COR_TEXTO, COR_SOMBRA)
    tela.blit(t1, (LARGURA // 2 - t1.get_width() // 2, y))
    tela.blit(t2, (LARGURA // 2 - t2.get_width() // 2, y + 26))
    pygame.draw.line(tela, cor_destaque, (330, y + 52), (LARGURA - 330, y + 52), 2)


def tela_inicio():
    botao = BOTAO_INICIO.copy()
    while True:
        clock.tick(FPS)
        mouse = pygame.mouse.get_pos()
        sobre = mouse_sobre_botao(botao, mouse)

        tela.blit(bg_inicio, (0, 0))
        if DEBUG_HITBOX:
            pygame.draw.rect(tela, (255, 60, 60), botao, 2)
        set_cursor(pygame.SYSTEM_CURSOR_HAND if sobre else pygame.SYSTEM_CURSOR_ARROW)
        pygame.display.flip()

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return "sair"
            if ajustar_hitbox_evento(ev, botao, "BOTAO_INICIO"):
                continue
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_m:
                toggle_mudo()
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and sobre:
                play_sfx(som_clique)
                return "jogo"


def tela_fim(vitoria, dados):
    bg = bg_vitoria if vitoria else bg_derrota
    botao = (BOTAO_VITORIA if vitoria else BOTAO_DERROTA).copy()
    nome_const = "BOTAO_VITORIA" if vitoria else "BOTAO_DERROTA"
    mostrar = True

    while True:
        clock.tick(FPS)
        mouse = pygame.mouse.get_pos()
        sobre = mouse_sobre_botao(botao, mouse)

        tela.blit(bg, (0, 0))

        if mostrar:
            linha = (
                f"Pontos: {dados['pontos']}/{META_PONTOS}  |  "
                f"Saudáveis: {dados['saudaveis']}  |  "
                f"Ultraprocessados: {dados['junk']}  |  H: ocultar"
            )
            lbl = texto_com_sombra(linha, fonte_resumo, COR_TEXTO, (20, 30, 40))
            tela.blit(lbl, (LARGURA // 2 - lbl.get_width() // 2, 14))

        if DEBUG_HITBOX:
            pygame.draw.rect(tela, (255, 60, 60), botao, 2)
        set_cursor(pygame.SYSTEM_CURSOR_HAND if sobre else pygame.SYSTEM_CURSOR_ARROW)
        pygame.display.flip()

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return "sair"
            if ajustar_hitbox_evento(ev, botao, nome_const):
                continue
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_m:
                    toggle_mudo()
                elif ev.key == pygame.K_h:
                    mostrar = not mostrar
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and sobre:
                play_sfx(som_clique)
                return "inicio"


def jogo():
    foods = pygame.sprite.Group()
    pontos = 0
    vidas = 3
    saudaveis = 0
    junk = 0
    timer_spawn = 0
    pausado = False
    dica = random.choice(DICAS)

    aviso_t = ""
    aviso_s = ""
    aviso_cor = (160, 240, 190)
    timer_aviso = 0

    while True:
        clock.tick(FPS)
        tela.fill(COR_FUNDO)

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return "sair", {"pontos": pontos, "saudaveis": saudaveis, "junk": junk}
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_p:
                    pausado = not pausado
                    if som_ok:
                        try:
                            if pausado:
                                dica = random.choice(DICAS)
                                pygame.mixer.music.pause()
                            else:
                                pygame.mixer.music.unpause()
                        except pygame.error:
                            pass
                elif ev.key == pygame.K_m:
                    toggle_mudo()
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and not pausado:
                for food in list(foods):
                    if food.rect.collidepoint(ev.pos):
                        aviso_t, aviso_s = mensagem_comida(food.caminho_rel, food.saudavel)
                        if food.saudavel:
                            pontos += 1
                            saudaveis += 1
                            aviso_cor = (150, 245, 185)
                            play_sfx(som_acerto)
                        else:
                            vidas -= 1
                            junk += 1
                            aviso_cor = (255, 210, 120)
                            play_sfx(som_erro)
                        timer_aviso = TEMPO_FEEDBACK
                        food.kill()
                        break

        if not pausado:
            timer_spawn += 1
            intervalo = max(24, 42 - (pontos // 3) * 3)
            if timer_spawn >= intervalo:
                if imgs_saudaveis or imgs_junk:
                    if imgs_saudaveis and (not imgs_junk or random.random() < 0.55):
                        foods.add(Food(random.choice(imgs_saudaveis), True, pontos))
                    else:
                        foods.add(Food(random.choice(imgs_junk), False, pontos))
                timer_spawn = 0
            foods.update()

        foods.draw(tela)

        hud_p = texto_com_sombra(f"Pontos: {pontos}/{META_PONTOS}", fonte_hud)
        hud_v = texto_com_sombra(f"Vidas: {vidas}", fonte_hud)
        hud_d = texto_com_sombra(f"P: Pausar  |  {'Mudo (M)' if mutado else 'Som (M)'}", fonte_sub)

        tela.blit(hud_p, (16, 12))
        tela.blit(hud_v, (16, 44))
        tela.blit(hud_d, (LARGURA - hud_d.get_width() - 18, 16))

        if timer_aviso > 0:
            desenhar_aviso(aviso_t, aviso_s, aviso_cor)
            timer_aviso -= 1

        if pausado:
            overlay = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
            overlay.fill((*COR_FUNDO, 130))
            tela.blit(overlay, (0, 0))
            p1 = texto_com_sombra("JOGO PAUSADO - P para continuar", fonte_hud)
            p2 = texto_com_sombra(dica, fonte_aviso)
            tela.blit(p1, (LARGURA // 2 - p1.get_width() // 2, ALTURA // 2 - 42))
            tela.blit(p2, (LARGURA // 2 - p2.get_width() // 2, ALTURA // 2 + 8))

        set_cursor(pygame.SYSTEM_CURSOR_ARROW)
        pygame.display.flip()

        resumo = {"pontos": pontos, "saudaveis": saudaveis, "junk": junk}
        if vidas <= 0:
            return "derrota", resumo
        if pontos >= META_PONTOS:
            return "vitoria", resumo


def main():
    tocar_musica()
    estado = "inicio"
    resumo = {"pontos": 0, "saudaveis": 0, "junk": 0}

    while estado != "sair":
        if estado == "inicio":
            estado = tela_inicio()
        elif estado == "jogo":
            estado, resumo = jogo()
        elif estado == "vitoria":
            estado = tela_fim(True, resumo)
        elif estado == "derrota":
            estado = tela_fim(False, resumo)

    if som_ok:
        try:
            pygame.mixer.music.stop()
        except pygame.error:
            pass
    pygame.quit()


if __name__ == "__main__":
    main()
