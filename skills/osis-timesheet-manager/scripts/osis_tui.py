"""Interface TUI interativa (Textual) para o Gestor de Horas e OSIs (Guri)."""

from datetime import date, timedelta
from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal, Vertical
from textual.widgets import (
    Button,
    DataTable,
    Footer,
    Header,
    Input,
    Label,
    Static,
    TabbedContent,
    TabPane,
)
from textual import work

try:
    from textual_plotext import PlotextPlot
    HAS_PLOTEXT = True
except ImportError:
    HAS_PLOTEXT = False

STANDARD_DAILY_HOURS = 8.5


def _progress_bar(spent: float, designated: float, width: int = 10) -> str:
    if designated <= 0:
        return "[" + "░" * width + "]"
    ratio = min(1.0, max(0.0, spent / designated))
    filled = int(round(ratio * width))
    return "[" + "█" * filled + "░" * (width - filled) + "]"


class OsisTuiApp(App):
    """Painel TUI interativo de OSIs e apontamento de horas."""

    TITLE = "GURI // Gestor de Horas e OSIs"
    SUB_TITLE = "Painel Interativo (Textual)"
    BINDINGS = [
        ("r", "refresh_data", "Atualizar"),
        ("q", "quit", "Sair"),
    ]

    CSS = """
    Screen {
        background: $surface;
    }

    #summary-bar {
        height: 3;
        margin: 0 1;
        padding: 0 1;
        border: round $accent;
        content-align: left middle;
    }

    #main-tabs {
        height: 1fr;
        margin: 0 1;
    }

    DataTable {
        height: 1fr;
        border: round $primary-background;
    }

    #report-panel {
        height: auto;
        margin: 1 0 0 0;
        padding: 1;
        border: round $success;
    }

    #report-title {
        text-style: bold;
        color: $success;
        margin-bottom: 1;
    }

    .form-row {
        height: 3;
        align-vertical: middle;
    }

    .form-label {
        width: 12;
        padding-top: 1;
    }

    #inp-act {
        width: 14;
        margin-right: 2;
    }

    #inp-hours {
        width: 10;
        margin-right: 2;
    }

    #inp-date {
        width: 16;
        margin-right: 2;
    }

    #btn-submit {
        width: 18;
    }

    #week-split {
        height: 1fr;
    }

    .half-pane {
        width: 1fr;
        height: 1fr;
        margin: 0 1 0 0;
    }

    .section-title {
        text-style: bold;
        color: $accent;
        margin: 0 0 1 0;
    }

    #weekly-plot {
        height: 14;
        margin-bottom: 1;
        border: round $primary-background;
    }
    """

    def __init__(self, client):
        super().__init__()
        self.client = client
        self.activities = []
        self.weekly = []

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Static("Carregando dados do servidor OSIS...", id="summary-bar")

        with TabbedContent(id="main-tabs"):
            with TabPane("Atividades & Apontar", id="tab-acts"):
                yield DataTable(id="tbl-acts", cursor_type="row")
                with Container(id="report-panel"):
                    yield Label("Lançamento Rápido (clique em uma atividade acima para preencher o ID)", id="report-title")
                    with Horizontal(classes="form-row"):
                        yield Label("ID Ativ.:", classes="form-label")
                        yield Input(placeholder="Ex: 94001", id="inp-act")
                        yield Label("Horas:", classes="form-label")
                        yield Input(value="8.5", id="inp-hours")
                        yield Label("Data:", classes="form-label")
                        yield Input(value=date.today().strftime("%Y-%m-%d"), id="inp-date")
                        yield Button("Lançar Horas", variant="success", id="btn-submit")

            with TabPane("Semana & Pendências", id="tab-week"):
                with Horizontal(id="week-split"):
                    with Vertical(classes="half-pane"):
                        yield Label("Semana Vigente (Seg a Sex)", classes="section-title")
                        yield DataTable(id="tbl-week")
                    with Vertical(classes="half-pane"):
                        yield Label("Pendências no Mês Corrente", classes="section-title")
                        yield DataTable(id="tbl-missing")

            with TabPane("Histórico Semanal", id="tab-history"):
                if HAS_PLOTEXT:
                    yield PlotextPlot(id="weekly-plot")
                yield DataTable(id="tbl-history")

        yield Footer()

    def on_mount(self) -> None:
        tbl_acts = self.query_one("#tbl-acts", DataTable)
        tbl_acts.add_columns("ID", "OSI / Projeto", "Atividade", "Descrição", "Progresso", "Gasto/Plan", "Saldo")

        tbl_week = self.query_one("#tbl-week", DataTable)
        tbl_week.add_columns("Dia", "Horas", "Atividade / OSI")

        tbl_missing = self.query_one("#tbl-missing", DataTable)
        tbl_missing.add_columns("Data", "Apontado", "Faltam", "Situação")

        tbl_hist = self.query_one("#tbl-history", DataTable)
        tbl_hist.add_columns("Semana", "Início", "Total (h)", "Meta 42.5h")

        self.load_data()

    def action_refresh_data(self) -> None:
        self.query_one("#summary-bar", Static).update("Atualizando dados do servidor OSIS...")
        self.load_data()

    @work(exclusive=True, thread=True)
    def load_data(self) -> None:
        try:
            activities = self.client.get_all_user_activities()
            weekly = self.client.get_weekly_summary()
            self.call_from_thread(self._populate_ui, activities, weekly)
        except Exception as exc:
            self.call_from_thread(self._show_error, f"Erro ao sincronizar: {exc}")

    def _show_error(self, msg: str) -> None:
        self.query_one("#summary-bar", Static).update(f"[bold red]{msg}[/bold red]")
        self.notify(msg, severity="error")

    def _populate_ui(self, activities, weekly) -> None:
        self.activities = activities
        self.weekly = weekly
        today = date.today()

        # 1. Tabela de Atividades
        tbl_acts = self.query_one("#tbl-acts", DataTable)
        tbl_acts.clear()
        total_balance = 0.0
        for act in activities:
            osi_short = act["osi_title"].split(" - ")[0] if " - " in act["osi_title"] else act["osi_title"]
            bar = _progress_bar(act["spent"], act["designated"], width=10)
            ratio_str = f"{act['spent']:.1f}h / {act['designated']:.1f}h"
            bal = act["balance"]
            total_balance += bal
            bal_str = f"{bal:.1f}h" if act["spent"] <= act["designated"] else f"Estouro +{act['spent'] - act['designated']:.1f}h"
            desc = (act["description"] or "").strip()
            if len(desc) > 58:
                desc = desc[:55] + "..."
            tbl_acts.add_row(str(act["id"]), osi_short, act["name"], desc, bar, ratio_str, bal_str, key=str(act["id"]))

        # 2. Consolidar logs do mês
        month_prefix = today.strftime("%Y-%m")
        month_logs = []
        daily_totals = {}
        for act in activities:
            for log in act["daily_logs"]:
                if log["data"].startswith(month_prefix):
                    month_logs.append({
                        "data": log["data"],
                        "horas": log["horas"],
                        "act_name": act["name"],
                        "osi_title": act["osi_title"],
                    })
                    daily_totals[log["data"]] = daily_totals.get(log["data"], 0.0) + log["horas"]

        # 3. Semana vigente (Seg a Sex)
        tbl_week = self.query_one("#tbl-week", DataTable)
        tbl_week.clear()
        start_week = today - timedelta(days=today.weekday())
        week_total = 0.0
        for offset in range(5):
            cur = start_week + timedelta(days=offset)
            d_str = cur.strftime("%Y-%m-%d")
            d_lbl = cur.strftime("%d/%m (%a)")
            items = [l for l in month_logs if l["data"] == d_str]
            d_tot = sum(x["horas"] for x in items)
            week_total += d_tot
            if not items:
                sit = "Pendente (hoje)" if cur == today else ("Dia futuro" if cur > today else "SEM REGISTRO")
                tbl_week.add_row(d_lbl, "0.0h", sit)
            else:
                for idx, it in enumerate(items):
                    osi_short = it["osi_title"].split(" - ")[0] if " - " in it["osi_title"] else it["osi_title"]
                    tbl_week.add_row(d_lbl if idx == 0 else "", f"{it['horas']:.1f}h", f"{it['act_name']} ({osi_short})")

        # 4. Pendências do mês
        tbl_missing = self.query_one("#tbl-missing", DataTable)
        tbl_missing.clear()
        cursor = date(today.year, today.month, 1)
        missing_days = 0
        missing_hours = 0.0
        while cursor <= today:
            if cursor.weekday() < 5:
                d_str = cursor.strftime("%Y-%m-%d")
                logged = daily_totals.get(d_str, 0.0)
                if logged < STANDARD_DAILY_HOURS:
                    diff = STANDARD_DAILY_HOURS - logged
                    missing_days += 1
                    missing_hours += diff
                    sit = "Hoje (ao fim do dia)" if cursor == today else ("Zerado" if logged == 0 else "Parcial")
                    tbl_missing.add_row(cursor.strftime("%d/%m (%a)"), f"{logged:.1f}h", f"-{diff:.1f}h", sit)
            cursor += timedelta(days=1)

        if missing_days == 0:
            tbl_missing.add_row("-", "-", "0.0h", "Mês 100% em dia!")

        # 5. Histórico semanal + gráfico plotext
        tbl_hist = self.query_one("#tbl-history", DataTable)
        tbl_hist.clear()
        recent = weekly[:8]
        for w in recent:
            h = float(w.get("totalHours", 0) or 0)
            bar = _progress_bar(h, 42.5, width=10)
            tbl_hist.add_row(str(w.get("startDate", "Semana")), str(w.get("start", "")), f"{h:.1f}h", bar)

        if HAS_PLOTEXT and recent:
            plot_widget = self.query_one("#weekly-plot", PlotextPlot)
            plt = plot_widget.plt
            plt.clear_figure()
            ordered = list(reversed(recent))
            labels = [str(w.get("startDate", ""))[-2:] for w in ordered]
            values = [float(w.get("totalHours", 0) or 0) for w in ordered]
            plt.bar(labels, values, color="cyan")
            plt.hline(42.5, color="green")
            plt.title("Horas por Semana (Meta: 42.5h)")
            plt.xlabel("Semana")
            plt.ylabel("Horas")
            plot_widget.refresh()

        # 6. Barra de resumo superior
        summary = (
            f"[bold cyan]Usuário:[/] {self.client.user}  |  "
            f"[bold cyan]Hoje:[/] {today.strftime('%d/%m/%Y')}  |  "
            f"[bold green]Semana:[/] {week_total:.1f}h / 42.5h  |  "
            f"[bold yellow]Pendências mês:[/] {missing_days} dia(s) (-{missing_hours:.1f}h)  |  "
            f"[bold magenta]Saldo OSIs:[/] {total_balance:.1f}h"
        )
        self.query_one("#summary-bar", Static).update(summary)
        self.notify("Dados sincronizados com sucesso.", timeout=2)

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        if event.data_table.id == "tbl-acts" and event.row_key is not None:
            act_id = str(event.row_key.value)
            self.query_one("#inp-act", Input).value = act_id
            self.notify(f"Atividade {act_id} selecionada para lançamento.", timeout=2)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn-submit":
            act_id = self.query_one("#inp-act", Input).value.strip()
            hours_raw = self.query_one("#inp-hours", Input).value.strip().replace(",", ".")
            date_str = self.query_one("#inp-date", Input).value.strip()
            if not act_id:
                self.notify("Informe ou clique em uma atividade.", severity="warning")
                return
            try:
                hours = float(hours_raw)
                if hours <= 0:
                    raise ValueError
            except ValueError:
                self.notify("Quantidade de horas inválida.", severity="error")
                return
            self._submit_report(act_id, hours, date_str)

    @work(exclusive=True, thread=True)
    def _submit_report(self, act_id: str, hours: float, date_str: str) -> None:
        ok, msg = self.client.report_hours(act_id, hours, date_str)
        if ok:
            self.call_from_thread(self.notify, msg, severity="information")
            self.load_data()
        else:
            self.call_from_thread(self.notify, msg, severity="error")


def run_tui(client) -> None:
    app = OsisTuiApp(client)
    app.run()
