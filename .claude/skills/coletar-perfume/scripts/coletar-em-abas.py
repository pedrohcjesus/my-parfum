"""Coleta uma lista de perfumes do Fragrantica numa única janela do Safari, um perfume por aba nova.

Uso:
  python3 -I coletar-em-abas.py --janela ID --urls ARQUIVO --saida PASTA --prefixo boticario
                                --controle PASTA_TEMPORARIA --trabalhador 1 [--segundos 540] [--limite N]
                                [--intervalo-entre-abas 10]

Vários trabalhadores podem rodar ao mesmo tempo com a mesma lista: cada perfume é reservado por um só.
A aba nunca precisa vir para a frente. É retomável: o que já tem arquivo é pulado.
Última linha da saída: CONCLUIDO, CONTINUAR (rode de novo) ou PAROU <motivo> (não rode de novo).
"""
import argparse
import contextlib
import datetime
import fcntl
import json
import os
import re
import subprocess
import time
from pathlib import Path

SCRIPTS_FOLDER = Path(__file__).resolve().parent
OTHER_TAB = "__OUTRA_ABA__"
MAXIMUM_SCROLL_STEPS = 60
SCROLL_PAUSE_SECONDS = 0.7
MAXIMUM_ATTEMPTS = 2
MAXIMUM_CONSECUTIVE_FAILURES = 3
SECONDS_RESERVED_PER_PERFUME = 75
BLOCK_PATTERN = re.compile(
    r"too many requests|error 429|just a moment|verify you are (a )?human|are you a robot|access denied|you have been blocked|captcha challenge",
    re.IGNORECASE,
)
GENDER_BY_TITLE = (("for women and men", "unisex"), ("for men", "male"), ("for women", "female"))

SCROLL_SCRIPT = """(() => {
  window.scrollBy(0, 700);
  return JSON.stringify({
    ready: document.readyState === 'complete',
    bottom: window.scrollY + window.innerHeight >= document.body.scrollHeight - 50,
    title: document.title,
    path: location.pathname,
    start: (document.body.innerText || '').slice(0, 600)
  });
})()"""

TAB_ACTION_SCRIPT = """
const environment = $.NSProcessInfo.processInfo.environment;
const read = name => environment.objectForKey(name).js;
const safari = Application("Safari");
const browserWindow = safari.windows.byId(parseInt(read("WINDOW_IDENTIFIER")));
const marker = read("TAB_MARKER");
const addresses = browserWindow.tabs.url();
const position = addresses.findIndex(address => address && address.endsWith(marker));
let result = "__SEM_ABA__";
if (position >= 0) {
  if (read("ACTION") === "close") { safari.close(browserWindow.tabs[position]); result = "fechada"; }
  else { result = safari.doJavaScript(read("PAGE_CODE"), {in: browserWindow.tabs[position]}); }
}
result;
"""

OPEN_TAB_SCRIPT = """
const environment = $.NSProcessInfo.processInfo.environment;
const safari = Application("Safari");
const browserWindow = safari.windows.byId(parseInt(environment.objectForKey("WINDOW_IDENTIFIER").js));
browserWindow.tabs.push(safari.Tab({url: environment.objectForKey("PAGE_ADDRESS").js}));
"aberta";
"""


class BlockedError(Exception):
    """O site mostrou bloqueio ou verificação: parar tudo, sem contornar."""


class StopRequestedError(Exception):
    """Outro trabalhador mandou parar: não abrir mais nenhuma aba."""


class CollectionError(Exception):
    """Este perfume não pôde ser coletado agora."""


def slug_from_address(address):
    last_segment = address.split("?")[0].split("#")[0].rstrip("/").rsplit("/", 1)[-1]
    return re.sub(r"-\d+\.html$", "", last_segment).lower()


def identifier_from_address(address):
    return re.search(r"-(\d+)\.html", address).group(1)


def build_file_names(addresses, prefix):
    """Um nome por endereço; nomes repetidos ganham o número da página para não se sobrescreverem."""
    slugs = [slug_from_address(address) for address in addresses]
    names = {}
    for address, slug in zip(addresses, slugs):
        suffix = f"-{identifier_from_address(address)}" if slugs.count(slug) > 1 else ""
        names[address] = f"{prefix}-{slug}{suffix}.json"
    return names


def describe_from_title(title, address):
    year = re.search(r"(\d{4})\s*$", title)
    name = re.split(r"\s+O Botic[aá]rio\b", title)[0].strip()
    if not name or name == title:
        name = slug_from_address(address).replace("-", " ").title()
    gender = next((value for text, value in GENDER_BY_TITLE if text in title), None)
    return {"nome": name, "ano": int(year.group(1)) if year else None, "genero_marcado": gender}


def has_missing_sections(data):
    """Há votos na página, mas as seções que carregam ao rolar vieram vazias."""
    if not data.get("votos_nota"):
        return False
    return not data.get("ratings") or not data.get("accords")


class SafariWindow:
    """Fala com uma janela do Safari; abrir e fechar aba são exclusivos porque mudam a posição das outras."""

    def __init__(self, window_identifier, control_folder, run_command=subprocess.run):
        self.window_identifier = str(window_identifier)
        self.lock_path = Path(control_folder) / "safari.lock"
        self.run_command = run_command

    @contextlib.contextmanager
    def _lock(self, mode):
        with open(f"{self.lock_path}.fila", "w") as queue_file, open(self.lock_path, "w") as lock_file:
            fcntl.flock(queue_file, fcntl.LOCK_EX)
            fcntl.flock(lock_file, mode)
            fcntl.flock(queue_file, fcntl.LOCK_UN)
            yield

    def _run(self, script, variables):
        environment = {**os.environ, "WINDOW_IDENTIFIER": self.window_identifier, **variables}
        completed = self.run_command(
            ["osascript", "-l", "JavaScript", "-e", script],
            env=environment, capture_output=True, text=True, timeout=60,
        )
        if completed.returncode != 0:
            raise CollectionError(f"Safari não respondeu: {completed.stderr.strip()[:200]}")
        return completed.stdout.rstrip("\n")

    def open_tab(self, address):
        with self._lock(fcntl.LOCK_EX):
            self._run(OPEN_TAB_SCRIPT, {"PAGE_ADDRESS": address})

    def run_in_tab(self, marker, page_code):
        guarded_code = f"location.hash === '{marker}' ? (\n{page_code.strip().rstrip(';')}\n) : '{OTHER_TAB}'"
        with self._lock(fcntl.LOCK_SH):
            return self._run(TAB_ACTION_SCRIPT, {"TAB_MARKER": marker, "ACTION": "run", "PAGE_CODE": guarded_code})

    def close_tab(self, marker):
        with self._lock(fcntl.LOCK_EX):
            self._run(TAB_ACTION_SCRIPT, {"TAB_MARKER": marker, "ACTION": "close", "PAGE_CODE": ""})


class TabThrottle:
    """Intervalo mínimo entre abas novas, somando todos os trabalhadores, para não passar do limite do site."""

    def __init__(self, control_folder, interval_seconds, clock=time.time, sleep=time.sleep):
        self.record_path = Path(control_folder) / "ultima-aba"
        self.interval_seconds = interval_seconds
        self.clock = clock
        self.sleep = sleep

    def wait_for_turn(self):
        if not self.interval_seconds:
            return
        with open(self.record_path, "a+") as record:
            fcntl.flock(record, fcntl.LOCK_EX)
            record.seek(0)
            previous = float(record.read() or 0)
            remaining = previous + self.interval_seconds - self.clock()
            if remaining > 0:
                self.sleep(remaining)
            record.seek(0)
            record.truncate()
            record.write(str(self.clock()))


class PerfumeCollector:
    def __init__(self, browser, extractor_code, more_reviews_code, sleep=time.sleep, throttle=None,
                 stop_requested=lambda: False):
        self.throttle = throttle
        self.stop_requested = stop_requested
        self.browser = browser
        self.extractor_code = extractor_code
        self.more_reviews_code = more_reviews_code
        self.sleep = sleep

    def collect(self, address, marker):
        if self.throttle:
            self.throttle.wait_for_turn()
        if self.stop_requested():  # o bloqueio pode ter chegado durante a espera
            raise StopRequestedError()
        self.browser.open_tab(address + marker)
        try:
            self.sleep(3)
            self._scroll_to_bottom(address, marker)
            for _ in range(3):
                if self.browser.run_in_tab(marker, self.more_reviews_code) in ("0", OTHER_TAB):
                    break
                self.sleep(1.2)
            self._scroll_to_bottom(address, marker)
            return self._extract(address, marker)
        except BlockedError:
            marker = None  # a aba fica aberta para o Pedro ver o bloqueio
            raise
        finally:
            if marker:
                self.browser.close_tab(marker)

    def _scroll_to_bottom(self, address, marker):
        expected_path = "/" + address.split("/", 3)[3]
        for step in range(MAXIMUM_SCROLL_STEPS):
            answer = self.browser.run_in_tab(marker, SCROLL_SCRIPT)
            if answer.startswith("{"):
                state = json.loads(answer)
                if BLOCK_PATTERN.search(state["title"] + " " + state["start"]):
                    raise BlockedError(f"{state['title'][:80]} em {address}")
                if state["ready"] and state["path"] == expected_path and state["bottom"] and step >= 3:
                    return
            elif step >= 20:
                raise CollectionError(f"a aba não carregou ({answer or 'sem resposta'})")
            self.sleep(SCROLL_PAUSE_SECONDS)

    def _extract(self, address, marker):
        answer = self.browser.run_in_tab(marker, self.extractor_code)
        if not answer.startswith("{"):
            raise CollectionError(f"extração sem resposta ({answer})")
        data = json.loads(answer)
        data["url"] = data["url"].split("#")[0]
        if data["url"].rstrip("/") != address.rstrip("/"):
            raise CollectionError(f"página diferente: {data['url']}")
        if "Botic" not in data["titulo"]:
            raise CollectionError(f"título inesperado: {data['titulo'][:80]}")
        return data


class PerfumeRepository:
    def __init__(self, output_folder, control_folder, file_names):
        self.output_folder = Path(output_folder)
        self.claims_folder = Path(control_folder) / "reservas"
        self.file_names = file_names
        self.output_folder.mkdir(parents=True, exist_ok=True)
        self.claims_folder.mkdir(parents=True, exist_ok=True)

    def is_saved(self, address):
        return (self.output_folder / self.file_names[address]).exists()

    def claim(self, address):
        claim_path = self.claims_folder / identifier_from_address(address)
        for _ in range(2):
            try:
                with open(claim_path, "x") as claim_file:
                    claim_file.write(str(os.getpid()))
                return True
            except FileExistsError:
                if self._owner_is_alive(claim_path):
                    return False
                claim_path.unlink(missing_ok=True)
        return False

    def release(self, address):
        (self.claims_folder / identifier_from_address(address)).unlink(missing_ok=True)

    @staticmethod
    def _owner_is_alive(claim_path):
        try:
            os.kill(int(claim_path.read_text()), 0)
            return True
        except (ValueError, ProcessLookupError, FileNotFoundError):
            return False

    def save(self, address, data, collected_on):
        record = {**data, "coletado_em": collected_on, **describe_from_title(data["titulo"], address)}
        record["observacao"] = "Contagens com 'k' no Fragrantica vêm arredondadas; percentuais derivados são aproximados."
        if has_missing_sections(data):
            record["incompleto"] = True
        target = self.output_folder / self.file_names[address]
        temporary = target.with_suffix(".parcial")
        temporary.write_text(json.dumps(record, ensure_ascii=False, indent=1))
        temporary.replace(target)
        return record


class CollectionRun:
    def __init__(self, collector, repository, control_folder, worker, clock=time.monotonic, sleep=time.sleep):
        self.collector = collector
        self.repository = repository
        self.control_folder = Path(control_folder)
        self.stop_file = self.control_folder / "PARAR"
        self.worker = worker
        self.clock = clock
        self.sleep = sleep

    def run(self, addresses, seconds_budget, limit=None):
        started = self.clock()
        saved_count, failed_count, consecutive_failures = 0, 0, 0
        for address in addresses:
            if self.stop_file.exists():
                return saved_count, failed_count, f"PAROU {self.stop_file.read_text()[:200]}"
            if self.repository.is_saved(address) or self._gave_up(address):
                continue
            if (limit is not None and saved_count >= limit) or self.clock() - started > seconds_budget - SECONDS_RESERVED_PER_PERFUME:
                return saved_count, failed_count, "CONTINUAR"
            if not self.repository.claim(address):
                continue
            try:
                record = self._collect_with_retry(address)
                saved_count, consecutive_failures = saved_count + 1, 0
                print(f"ok {record['nome']} | votos {record.get('votos_nota')} | reviews {len(record['reviews'])}"
                      f"{' | INCOMPLETO' if record.get('incompleto') else ''}", flush=True)
            except StopRequestedError:
                return saved_count, failed_count, f"PAROU {self.stop_file.read_text()[:200]}"
            except BlockedError as error:
                self.stop_file.write_text(f"bloqueio do site: {error}")
                return saved_count, failed_count, f"PAROU bloqueio do site: {error}"
            except (CollectionError, subprocess.TimeoutExpired, ValueError) as error:
                failed_count, consecutive_failures = failed_count + 1, consecutive_failures + 1
                self._record_failure(address, error)
                if consecutive_failures >= MAXIMUM_CONSECUTIVE_FAILURES:
                    self.stop_file.write_text(f"{consecutive_failures} falhas seguidas no trabalhador {self.worker}: {error}")
                    return saved_count, failed_count, f"PAROU {consecutive_failures} falhas seguidas: {error}"
            finally:
                self.repository.release(address)
            self.sleep(1.5)
        return saved_count, failed_count, "CONCLUIDO"

    def _collect_with_retry(self, address):
        for attempt in range(1, MAXIMUM_ATTEMPTS + 1):
            marker = f"#coleta-{self.worker}-{identifier_from_address(address)}-{attempt}"
            try:
                data = self.collector.collect(address, marker)
            except CollectionError:
                if attempt == MAXIMUM_ATTEMPTS:
                    raise
                self.sleep(5)
                continue
            if has_missing_sections(data) and attempt < MAXIMUM_ATTEMPTS:
                self.sleep(5)
                continue
            return self.repository.save(address, data, datetime.date.today().isoformat())

    def _gave_up(self, address):
        return (self.control_folder / "falhas" / identifier_from_address(address)).exists()

    def _record_failure(self, address, error):
        folder = self.control_folder / "falhas"
        folder.mkdir(exist_ok=True)
        (folder / identifier_from_address(address)).write_text(f"{address}\n{error}\n")
        print(f"FALHA {address}: {error}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--janela", required=True)
    parser.add_argument("--urls", required=True)
    parser.add_argument("--saida", required=True)
    parser.add_argument("--prefixo", required=True)
    parser.add_argument("--controle", required=True)
    parser.add_argument("--trabalhador", required=True, type=int)
    parser.add_argument("--segundos", type=int, default=540)
    parser.add_argument("--limite", type=int)
    parser.add_argument("--intervalo-entre-abas", type=float, default=10)
    arguments = parser.parse_args()

    addresses = [line.strip() for line in Path(arguments.urls).read_text().splitlines() if line.strip()]
    Path(arguments.controle).mkdir(parents=True, exist_ok=True)
    collector = PerfumeCollector(
        SafariWindow(arguments.janela, arguments.controle),
        (SCRIPTS_FOLDER / "extrair-fragrantica.js").read_text(),
        (SCRIPTS_FOLDER / "mostrar-mais-reviews.js").read_text(),
        throttle=TabThrottle(arguments.controle, arguments.intervalo_entre_abas),
        stop_requested=(Path(arguments.controle) / "PARAR").exists,
    )
    repository = PerfumeRepository(arguments.saida, arguments.controle, build_file_names(addresses, arguments.prefixo))
    run = CollectionRun(collector, repository, arguments.controle, arguments.trabalhador)
    saved_count, failed_count, outcome = run.run(addresses, arguments.segundos, arguments.limite)
    total_saved = sum(repository.is_saved(address) for address in addresses)
    print(f"trabalhador {arguments.trabalhador}: +{saved_count} salvos, {failed_count} falhas, total {total_saved}/{len(addresses)}")
    print(outcome)


if __name__ == "__main__":
    main()
