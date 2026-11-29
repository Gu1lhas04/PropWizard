import time
from bs4 import BeautifulSoup
import logging

logger = logging.getLogger(__name__)

URL_PRINCIPAL = "https://www.covers.com/sport/basketball/nba/odds"

# ==============================================================================
# 1. FUNÇÕES DE LIMPEZA E NAVEGAÇÃO
# ==============================================================================
def fechar_popup_mlb(page):
    try:
        # Botão específico que encontraste
        page.evaluate("if(document.querySelector('#mlb-modal-close-btn')) document.querySelector('#mlb-modal-close-btn').click()")
        # Genéricos
        page.evaluate("document.querySelectorAll('.closeModal, .modal-close').forEach(b => b.click())")
    except: pass

def preparar_pagina_do_jogo(page):
    logger.info("   -> A preparar página...")
    
    # 1. Tentar clicar na aba "Player Props" se ela existir (muito comum na página /odds)
    try:
        # Procura por tabs que contenham o texto "Props"
        page.evaluate("""
            () => {
                const tabs = document.querySelectorAll('div.covers-CoversMatchups-subHeader a, ul.nav-tabs li a');
                tabs.forEach(tab => {
                    if (tab.innerText.includes('Props') || tab.innerText.includes('Player')) {
                        tab.click();
                    }
                });
            }
        """)
        time.sleep(1)
    except: pass

    # 2. Scroll e Expandir (A tua técnica que já funcionava)
    for _ in range(5):
        page.mouse.wheel(0, 1000)
        time.sleep(0.5)
        fechar_popup_mlb(page)
        
        try:
            page.evaluate("""
                () => {
                    // Expandir Mercados (setas)
                    document.querySelectorAll('button[aria-expanded="False"]').forEach(btn => btn.click());
                    // Expandir Jogadores (More Players)
                    document.querySelectorAll('button.morePlayersBtn').forEach(btn => {
                        if(btn.offsetParent !== null) btn.click();
                    });
                }
            """)
        except: pass
        time.sleep(0.5)

# ==============================================================================
# 2. RADAR (Corrigido para manter o link /odds)
# ==============================================================================
def buscar_jogos_validos():
    from playwright.sync_api import sync_playwright
    links_jogos = []

    with sync_playwright() as p:
        logger.info(f"📡 Acedendo à lista: {URL_PRINCIPAL}")
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        try:
            page.goto(URL_PRINCIPAL, timeout=60000, wait_until="domcontentloaded")
            time.sleep(3)
            fechar_popup_mlb(page)
            page.mouse.wheel(0, 500)
            time.sleep(1)
            html = page.content()
        except Exception as e:
            logger.warning(f"Erro lista: {e}")
            browser.close()
            return []
        browser.close()

    soup = BeautifulSoup(html, 'html.parser')
    linhas = soup.find_all('tr', class_='oddsGameRow')
    logger.info(f"🔎 Analisando {len(linhas)} linhas...")

    for row in linhas:
        try:
            # Filtro de Status (Final/Live)
            status_div = row.find('div', class_='game-time')
            if status_div:
                classes = status_div.get('class', [])
                if 'final-status' in classes or 'live-status' in classes:
                    continue
            
            # Extrair Link
            link_tag = row.find('a', attrs={'data-linkcont': 'nba-odds-odds-and-props-link'})
            
            if link_tag and link_tag.get('href'):
                href = link_tag['href']
                
                # Constrói o link absoluto
                if href.startswith("http"):
                    url_final = href
                else:
                    url_final = f"https://www.covers.com{href}"
                
                # --- AQUI ESTAVA O ERRO ANTES ---
                # Removi a linha que forçava a mudança para /props
                # Agora ele mantém o link original (que deve terminar em /odds)
                
                if url_final not in links_jogos:
                    logger.info(f"   ✅ Jogo Válido: {url_final}")
                    links_jogos.append(url_final)
                    
        except: continue

    return links_jogos

# ==============================================================================
# 3. EXTRATOR
# ==============================================================================
def extrair_props_do_jogo(url):
    dados = []
    from playwright.sync_api import sync_playwright
    logger.info(f"\n🚀 A processar: {url}") # Confirma no terminal se termina em /odds

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={'width': 1920, 'height': 1080})
        
        try:
            page.goto(url, timeout=60000, wait_until="domcontentloaded")
            time.sleep(3)
            fechar_popup_mlb(page)
            
            # Prepara a página (clica na tab Props se preciso e expande)
            preparar_pagina_do_jogo(page)
            
            time.sleep(2)
            html = page.content()
        except Exception as e:
            logger.warning(f"   ❌ Erro: {e}")
            browser.close()
            return []
        browser.close()

    soup = BeautifulSoup(html, 'html.parser')
    
    # Tenta encontrar os blocos. 
    # Nota: Em /odds, às vezes a classe muda ligeiramente, mas card-header é padrão.
    market_blocks = soup.find_all('header', class_='card-header')
    
    if not market_blocks:
        logger.warning("   ⚠️ Aviso: 0 mercados encontrados. Confirma se o jogo tem Props disponíveis.")
        return []

    logger.info(f"   -> {len(market_blocks)} mercados encontrados.")

    for header in market_blocks:
        try:
            titulo = header.find('h2')
            if not titulo: continue
            nome_mercado = titulo.get_text(strip=True)
            
            # Filtro Opcional: Se quiseres ignorar "Game Odds" e focar só em jogadores
            # if "Game" in nome_mercado or "Spread" in nome_mercado: continue

            corpo = header.find_next_sibling('div', class_='card-body')
            # Fallback ID
            if not corpo:
                hid = header.get('id', '')
                if hid: corpo = soup.find('div', id=hid.replace('header', 'body'))

            if corpo:
                jogadores = corpo.find_all('div', class_='playerContainer')
                for div_jog in jogadores:
                    try:
                        nome_jogador = div_jog.find('span', class_='category').get_text(strip=True)
                        linha_pai = div_jog.find_parent('a')
                        if linha_pai:
                            tabela = linha_pai.find_next_sibling('table')
                            if tabela:
                                odds = tabela.find_all('div', class_='oddsSide')
                                if len(odds) >= 2:
                                    dados.append({
                                        'Jogo': url.split('/')[-2],
                                        'Jogador': nome_jogador,
                                        'Mercado': nome_mercado,
                                        'Over': odds[0].get_text(" ", strip=True),
                                        'Under': odds[1].get_text(" ", strip=True)
                                    })
                    except: continue
        except: continue
    return dados

# ==============================================================================
# MAIN
# ==============================================================================
if __name__ == "__main__":
    links = buscar_jogos_validos()
    
    if links:
        logger.info(f"\n🎯 A iniciar extração de {len(links)} jogos...")
        tudo = []
        for link in links:
            # Processa o link tal e qual como veio (com /odds)
            res = extrair_props_do_jogo(link)
            tudo.extend(res)
            time.sleep(2)
            
        if tudo:
            logger.info("\n" + "="*100)
            logger.info(f"{'JOGADOR':<25} | {'MERCADO':<25} | {'OVER':<15} | {'UNDER':<15}")
            logger.info("="*100)
            for d in tudo:
                p = d['Jogador'][:24]
                m = d['Mercado'][:24]
                logger.info(f"{p:<25} | {m:<25} | {d['Over']:<15} | {d['Under']:<15}")
        else:
            logger.info("Sem dados.")
    else:
        logger.info("Sem jogos válidos.")