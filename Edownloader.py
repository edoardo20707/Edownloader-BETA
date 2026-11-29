import os
import re
import shutil
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pyfiglet
import requests
from colorama import Fore, Style, init

init(autoreset=True)

scaricato_condiviso = 0
lock_progresso = threading.Lock()

# Inserisci qui eventuali proxy nel formato "http://IP:PORTA" o "socks5://IP:PORTA"
# Se la lista è vuota, userà direttamente la tua fibra.
LISTA_PROXY = []

TESTI = {
    'it': {
        'sub': ">>> MULTI-THREAD FIBRA EDITION <<<",
        'rec': "Consigliato per Gofile e Buzzheavier",
        'desc': "Scarica e unisci file giganti al massimo della tua banda",
        'paste': "[?] Incolla il link per il download (o 'q' per uscire):",
        'conn': "[*] Connessione al server e analisi del file...",
        'gofile_api': "[*] Link Gofile rilevato: recupero link diretto e token...",
        'gofile_ok': "[+] Link diretto Gofile ottenuto.",
        'gofile_fb': "[!] API Gofile non ha restituito un link diretto, provo accesso diretto...",
        'overload': "[!] Server sovraccarico/limitato ({}). Nuovo tentativo tra {:.1f}s...",
        'found': "[+] File trovato:",
        'size': "[-] Dimensione:",
        'dest': "Destinazione:",
        'ask_dest': "[?] Incolla il percorso di destinazione (premi INVIO per usare Download): ",
        'ask_threads': "\n[!] Scegli il numero di connessioni simultanee (1-32).\n    - 16 (Ottimale per Fibra 2.5 Gbps, buon bilanciamento CPU/SSD).\n    - 32 (Ottimale per Fibra 10 Gbps, richiede un ottimo processore e SSD NVMe veloce).\n    - 4-8  (Per connessioni standard o per non stressare il PC durante l'uso).\n[?] Inserisci il numero (premi INVIO per usare 16): ",
        'fast': "[!] Modalità Multi-Thread attiva: Download diviso in {} parti simultanee!\n",
        'merge': "\n\n[*] Unione delle parti in corso su SSD (buffer ottimizzato, non chiudere il programma)...",
        'no_split': "[!] Divisione file non supportata. Avvio standard in blocco unico...\n",
        'done': "\n\n[V] Download completato e salvato con successo!",
        'ready': "Pronto in:",
        'err_link': "\n[-] ERRORE: Link non valido. Usa un link con http:// o https://",
        'err_net': "\n[-] ERRORE DI RETE:",
        'err_unexp': "\n[-] ERRORE IMPREVISTO:",
        'speed': "MB/s",
        'eta': "ETA"
    },
    'en': {
        'sub': ">>> MULTI-THREAD FIBER EDITION <<<",
        'rec': "Recommended for Gofile and Buzzheavier",
        'desc': "Download and merge huge files at maximum bandwidth",
        'paste': "[?] Paste the download link (or 'q' to quit):",
        'conn': "[*] Connecting to server and analyzing file...",
        'gofile_api': "[*] Gofile link detected: fetching direct link and token...",
        'gofile_ok': "[+] Direct Gofile link acquired.",
        'gofile_fb': "[!] Gofile API did not return a direct link, trying direct request...",
        'overload': "[!] Server overloaded/rate-limited ({}). Retrying in {:.1f}s...",
        'found': "[+] File found:",
        'size': "[-] Size:",
        'dest': "Destination:",
        'ask_dest': "[?] Paste the destination path (press ENTER to use Downloads): ",
        'ask_threads': "\n[!] Choose the number of simultaneous connections (1-32).\n    - 16 (Optimal for 2.5 Gbps Fiber, good CPU/SSD balance).\n    - 32 (Optimal for 10 Gbps Fiber, requires a strong CPU and fast NVMe SSD).\n    - 4-8  (For standard networks or to lower PC load during use).\n[?] Enter the number (press ENTER to use 16): ",
        'fast': "[!] Multi-Thread Mode active: Download split into {} simultaneous parts!\n",
        'merge': "\n\n[*] Merging parts on SSD (optimized buffer, do not close the program)...",
        'no_split': "[!] File splitting not supported. Starting standard single-block download...\n",
        'done': "\n\n[V] Download completed and saved successfully!",
        'ready': "Ready in:",
        'err_link': "\n[-] ERROR: Invalid link. Use a link with http:// or https://",
        'err_net': "\n[-] NETWORK ERROR:",
        'err_unexp': "\n[-] UNEXPECTED ERROR:",
        'speed': "MB/s",
        'eta': "ETA"
    }
}

T = TESTI['it']


def scegli_lingua():
    global T
    os.system('cls' if os.name == 'nt' else 'clear')
    print(Fore.CYAN + Style.BRIGHT + "Seleziona la lingua / Choose language:\n[1] Italiano\n[2] English")
    scelta = input(Fore.WHITE + "> ").strip()
    T = TESTI['en'] if scelta == '2' else TESTI['it']


def stampa_arcobaleno(testo):
    colori = [Fore.RED, Fore.YELLOW, Fore.GREEN, Fore.CYAN, Fore.BLUE, Fore.MAGENTA]
    for linea in testo.split('\n'):
        if not linea.strip():
            print(linea)
            continue
        linea_colorata = ""
        for i, char in enumerate(linea):
            if char != ' ':
                linea_colorata += colori[i % len(colori)] + char
            else:
                linea_colorata += ' '
        print(linea_colorata + Style.RESET_ALL)


def mostra_banner():
    os.system('cls' if os.name == 'nt' else 'clear')
    banner = pyfiglet.figlet_format("EDOWNLOADER", font="slant")
    stampa_arcobaleno(banner)

    print(Fore.MAGENTA + Style.BRIGHT + f"           {T['sub']}")
    print(Fore.YELLOW + f"           {T['rec']}")
    if LISTA_PROXY:
        print(Fore.CYAN + f"           [ Proxy caricati: {len(LISTA_PROXY)} ]")
    print(Fore.BLUE + "=" * 70)
    print(Fore.WHITE + Style.BRIGHT + f" {T['desc']}")
    print(Fore.BLUE + "=" * 70 + "\n")


def pulisci_nome_file(nome):
    return re.sub(r'[\\/*?:"<>|]', "", nome)


def formatta_eta(secondi):
    if secondi is None or secondi <= 0 or secondi == float('inf'):
        return "--:--"
    sec = int(secondi)
    ore = sec // 3600
    minuti = (sec % 3600) // 60
    secondi_rim = sec % 60
    if ore > 0:
        return f"{ore:02d}:{minuti:02d}:{secondi_rim:02d}"
    return f"{minuti:02d}:{secondi_rim:02d}"


def risolvi_gofile(url, base_headers):
    match = re.search(r"gofile\.io/(?:d|myfiles)/([A-Za-z0-9_-]+)", url)
    if not match:
        return url, base_headers

    content_id = match.group(1)
    print(Fore.CYAN + T['gofile_api'])

    try:
        acc_resp = requests.post("https://api.gofile.io/accounts", headers=base_headers, timeout=15)
        token = None
        if acc_resp.ok:
            acc_data = acc_resp.json()
            if acc_data.get("status") == "ok":
                token = acc_data.get("data", {}).get("token")

        headers = base_headers.copy()
        if token:
            headers["Authorization"] = f"Bearer {token}"
            headers["Cookie"] = f"accountToken={token}"

        api_url = f"https://api.gofile.io/contents/{content_id}?wt=4fd6sg89d7s6"
        res = requests.get(api_url, headers=headers, timeout=15)
        if res.ok:
            data = res.json()
            if data.get("status") == "ok":
                children = data.get("data", {}).get("children", {})
                for _, child in children.items():
                    if child.get("type") == "file" and child.get("link"):
                        print(Fore.GREEN + T['gofile_ok'])
                        return child["link"], headers
    except Exception:
        pass

    print(Fore.YELLOW + T['gofile_fb'])
    return url, base_headers


def richiesta_con_bypass_overload(method, url, headers, max_tentativi=8, **kwargs):
    for tentativo in range(max_tentativi):
        proxy_dict = None
        if LISTA_PROXY:
            proxy_scelto = LISTA_PROXY[tentativo % len(LISTA_PROXY)]
            proxy_dict = {"http": proxy_scelto, "https": proxy_scelto}

        try:
            resp = requests.request(
                method,
                url,
                headers=headers,
                proxies=proxy_dict,
                timeout=kwargs.pop("timeout", 20),
                **kwargs
            )

            if resp.status_code in (429, 502, 503, 504, 520, 521, 522, 523, 524):
                resp.close()
                attesa = min(15.0, 0.8 * (1.6 ** tentativo))
                print(Fore.YELLOW + "\n" + T['overload'].format(f"HTTP {resp.status_code}", attesa))
                time.sleep(attesa)
                continue

            resp.raise_for_status()
            return resp

        except requests.exceptions.HTTPError as e:
            codice = e.response.status_code if e.response is not None else "HTTP"
            if codice in (429, 502, 503, 504, 520, 521, 522, 523, 524) and tentativo < max_tentativi - 1:
                attesa = min(15.0, 0.8 * (1.6 ** tentativo))
                print(Fore.YELLOW + "\n" + T['overload'].format(f"HTTP {codice}", attesa))
                time.sleep(attesa)
                continue
            raise
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
            if tentativo < max_tentativi - 1:
                attesa = min(15.0, 0.8 * (1.6 ** tentativo))
                time.sleep(attesa)
                continue
            raise


def scarica_pezzo(url, inizio, fine, nome_temp, headers, indice_motore):
    global scaricato_condiviso
    headers_chunk = headers.copy()
    headers_chunk['Range'] = f'bytes={inizio}-{fine}'

    max_tentativi = 10
    for tentativo in range(max_tentativi):
        scaricato_qui = 0
        proxy_dict = None
        if LISTA_PROXY:
            proxy_scelto = LISTA_PROXY[(indice_motore + tentativo) % len(LISTA_PROXY)]
            proxy_dict = {"http": proxy_scelto, "https": proxy_scelto}

        try:
            risposta = requests.get(
                url,
                headers=headers_chunk,
                stream=True,
                timeout=20,
                proxies=proxy_dict
            )

            if risposta.status_code in (429, 502, 503, 504, 520, 521, 522, 523, 524):
                risposta.close()
                time.sleep(min(12.0, 0.7 * (1.5 ** tentativo)))
                continue

            risposta.raise_for_status()

            with open(nome_temp, 'wb') as f:
                for chunk in risposta.iter_content(chunk_size=4194304):
                    if chunk:
                        f.write(chunk)
                        lunghezza = len(chunk)
                        scaricato_qui += lunghezza
                        with lock_progresso:
                            scaricato_condiviso += lunghezza
            return
        except Exception:
            with lock_progresso:
                scaricato_condiviso = max(0, scaricato_condiviso - scaricato_qui)
            time.sleep(min(12.0, 0.7 * (1.5 ** tentativo)))


def formatta_progresso(percentuale, progresso, velocita, eta_str):
    if velocita < 10:
        colore_vel = Fore.RED + Style.BRIGHT
    elif velocita < 50:
        colore_vel = Fore.YELLOW + Style.BRIGHT
    elif velocita < 100:
        colore_vel = Fore.GREEN + Style.BRIGHT
    else:
        colore_vel = Fore.CYAN + Style.BRIGHT

    testo_vel = f"{colore_vel}{velocita:.1f} {T['speed']}{Style.RESET_ALL}"
    testo_eta = f"{Fore.MAGENTA}{T['eta']}: {Fore.WHITE}{eta_str}{Style.RESET_ALL}"
    barra_piena = Fore.GREEN + '█' * progresso
    barra_vuota = Fore.BLACK + Style.BRIGHT + '-' * (50 - progresso)
    return f"\r{Fore.CYAN}[{barra_piena}{barra_vuota}{Fore.CYAN}] {Fore.WHITE}{percentuale}% | {testo_vel} | {testo_eta}    "


def scarica_file(url):
    global scaricato_condiviso
    try:
        print(Fore.YELLOW + T['conn'])

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            "Referer": url,
            "Origin": "https://gofile.io"
        }

        if "gofile.io/" in url:
            url, headers = risolvi_gofile(url, headers)
            headers["Referer"] = "https://gofile.io/"

        risposta_head = richiesta_con_bypass_overload("GET", url, headers=headers, stream=True, timeout=20)

        nome_file = "download.file"
        if 'Content-Disposition' in risposta_head.headers:
            match = re.search(r'filename="?([^";]+)"?', risposta_head.headers['Content-Disposition'])
            if match:
                nome_file = match.group(1)
        else:
            nome_file = url.split('/')[-1].split('?')[0] or "download.file"

        nome_file = pulisci_nome_file(nome_file)
        
        print(Fore.CYAN + "\n" + T['ask_dest'], end="")
        dest_input = input(Fore.WHITE).strip()
        if dest_input and os.path.isdir(dest_input):
            cartella_download = dest_input
        else:
            cartella_download = os.path.join(os.path.expanduser("~"), "Downloads")
        
        percorso_salvataggio = os.path.join(cartella_download, nome_file)

        dimensione_totale = int(risposta_head.headers.get('content-length', 0))
        supporta_range = risposta_head.headers.get('accept-ranges') == 'bytes'

        risposta_head.close()

        print(Fore.GREEN + f"\n{T['found']} {Fore.WHITE}{nome_file}")
        if dimensione_totale > 0:
            print(Fore.CYAN + f"{T['size']} {Fore.WHITE}{dimensione_totale / (1024 * 1024):.2f} MB")

        print(Fore.YELLOW + f"{T['dest']} {Fore.WHITE}{cartella_download}\n")

        scaricato_condiviso = 0
        avvio_globale = time.time()

        if supporta_range and dimensione_totale > 0:
            print(Fore.MAGENTA + T['ask_threads'], end="")
            thread_input = input(Fore.WHITE).strip()
            try:
                connessioni = int(thread_input)
                if connessioni < 1:
                    connessioni = 1
                elif connessioni > 32:
                    connessioni = 32
            except ValueError:
                connessioni = 16

            print(Fore.MAGENTA + Style.BRIGHT + "\n" + T['fast'].format(connessioni))

            dimensione_chunk = dimensione_totale // connessioni
            futures = []
            file_temporanei = []

            with ThreadPoolExecutor(max_workers=connessioni) as executor:
                for i in range(connessioni):
                    inizio = i * dimensione_chunk
                    fine = dimensione_totale - 1 if i == connessioni - 1 else (inizio + dimensione_chunk - 1)

                    nome_temp = f"{percorso_salvataggio}.part{i}"
                    file_temporanei.append(nome_temp)
                    futures.append(executor.submit(scarica_pezzo, url, inizio, fine, nome_temp, headers, i))

                tempo_inizio = time.time()
                bytes_inizio = scaricato_condiviso

                while any(not f.done() for f in futures):
                    time.sleep(0.5)
                    with lock_progresso:
                        attuale = max(0, scaricato_condiviso)

                    ora = time.time()
                    delta_t = ora - tempo_inizio
                    velocita = ((attuale - bytes_inizio) / delta_t) / (1024 * 1024) if delta_t > 0 else 0.0
                    velocita = max(0.0, velocita)

                    tempo_inizio = ora
                    bytes_inizio = attuale

                    tempo_trascorso = max(0.1, ora - avvio_globale)
                    vel_media_bps = attuale / tempo_trascorso
                    rimanenti = max(0, dimensione_totale - attuale)
                    eta_sec = (rimanenti / vel_media_bps) if vel_media_bps > 0 else None

                    percentuale = min(100, int(100 * attuale / dimensione_totale))
                    progresso = min(50, int(50 * attuale / dimensione_totale))

                    sys.stdout.write(formatta_progresso(percentuale, progresso, velocita, formatta_eta(eta_sec)))
                    sys.stdout.flush()

                sys.stdout.write(formatta_progresso(100, 50, 0.0, "00:00"))
                sys.stdout.flush()

            print(Fore.YELLOW + T['merge'])

            with open(percorso_salvataggio, 'wb') as file_finale:
                for nome_temp in file_temporanei:
                    if os.path.exists(nome_temp):
                        with open(nome_temp, 'rb') as f_part:
                            # Ottimizzazione: buffer da 16MB per sfruttare appieno la banda degli SSD/NVMe
                            shutil.copyfileobj(f_part, file_finale, length=16*1024*1024)
                        os.remove(nome_temp)

        else:
            print(Fore.MAGENTA + T['no_split'])
            risposta = richiesta_con_bypass_overload("GET", url, headers=headers, stream=True, timeout=20)

            tempo_inizio = time.time()
            bytes_inizio = scaricato_condiviso

            with open(percorso_salvataggio, 'wb') as file:
                for chunk in risposta.iter_content(chunk_size=4194304):
                    if chunk:
                        file.write(chunk)
                        scaricato_condiviso += len(chunk)

                        if dimensione_totale > 0:
                            attuale = scaricato_condiviso
                            ora = time.time()
                            delta_t = ora - tempo_inizio
                            if delta_t >= 0.5:
                                velocita = ((attuale - bytes_inizio) / delta_t) / (1024 * 1024)
                                tempo_inizio = ora
                                bytes_inizio = attuale

                                tempo_trascorso = max(0.1, ora - avvio_globale)
                                vel_media_bps = attuale / tempo_trascorso
                                rimanenti = max(0, dimensione_totale - attuale)
                                eta_sec = (rimanenti / vel_media_bps) if vel_media_bps > 0 else None

                                percentuale = min(100, int(100 * attuale / dimensione_totale))
                                progresso = min(50, int(50 * attuale / dimensione_totale))

                                sys.stdout.write(formatta_progresso(percentuale, progresso, velocita, formatta_eta(eta_sec)))
                                sys.stdout.flush()

            if dimensione_totale > 0:
                sys.stdout.write(formatta_progresso(100, 50, 0.0, "00:00"))
                sys.stdout.flush()

        print(Fore.GREEN + Style.BRIGHT + T['done'])
        print(Fore.WHITE + f"{T['ready']} {percorso_salvataggio}")

    except requests.exceptions.MissingSchema:
        print(Fore.RED + Style.BRIGHT + T['err_link'])
    except requests.exceptions.RequestException as e:
        print(Fore.RED + Style.BRIGHT + f"{T['err_net']} ({e})")
    except Exception as e:
        print(Fore.RED + Style.BRIGHT + f"{T['err_unexp']} {e}")


def main():
    scegli_lingua()
    mostra_banner()
    while True:
        try:
            print(Fore.CYAN + T['paste'])
            url = input(Fore.WHITE + "> ").strip()

            if url.lower() in ['q', 'quit', 'exit', 'esci']:
                break

            if url:
                scarica_file(url)

            print(Fore.BLUE + "\n" + "=" * 70 + "\n")
        except KeyboardInterrupt:
            break


if __name__ == "__main__":
    main()