"""Portfolio overview layout."""

from dash import html, dcc


def create_overview_layout() -> html.Div:
    """Create the portfolio overview page."""
    return html.Div([
        html.H2("Portfolio Overview", style={"marginBottom": "20px"}),

        # Stats cards
        html.Div([
            _stat_card("Status", "Offline", "#ff6b6b"),
            _stat_card("Balance", "-- USDT", "#4ecdc4"),
            _stat_card("Holdings", "-- BTC", "#45b7d1"),
            _stat_card("Total Value", "-- USDT", "#96ceb4"),
        ], style={"display": "flex", "gap": "20px", "marginBottom": "30px", "flexWrap": "wrap"}),

        # Info message
        html.Div([
            html.P(
                "Connect to Binance to see live portfolio data. "
                "Configure your API keys in .env and start the live trader.",
                style={"color": "#888", "textAlign": "center", "padding": "40px"},
            ),
        ], style={
            "backgroundColor": "#1a1a2e",
            "borderRadius": "8px",
            "border": "1px solid #333",
        }),

        # Trade history placeholder
        html.H3("Recent Trades", style={"marginTop": "30px"}),
        html.Div(id="trade-history-table", children=[
            html.P("No trades yet. Run a backtest or start live trading.",
                   style={"color": "#888", "padding": "20px"}),
        ], style={
            "backgroundColor": "#1a1a2e",
            "borderRadius": "8px",
            "border": "1px solid #333",
            "padding": "15px",
        }),
    ])


def _stat_card(title: str, value: str, color: str) -> html.Div:
    return html.Div([
        html.P(title, style={"margin": "0", "fontSize": "12px", "color": "#888"}),
        html.H3(value, style={"margin": "5px 0 0 0", "color": color}),
    ], style={
        "backgroundColor": "#1a1a2e",
        "borderRadius": "8px",
        "padding": "20px",
        "minWidth": "180px",
        "border": "1px solid #333",
        "flex": "1",
    })
