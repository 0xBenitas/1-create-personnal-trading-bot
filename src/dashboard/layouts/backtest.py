"""Backtest lab layout."""

from dash import html, dcc


def create_backtest_layout() -> html.Div:
    """Create the backtest lab page."""
    return html.Div([
        html.H2("Backtest Lab", style={"marginBottom": "20px"}),

        # Controls
        html.Div([
            # Strategy selector
            html.Div([
                html.Label("Strategy", style={"fontSize": "12px", "color": "#888"}),
                dcc.Dropdown(
                    id="bt-strategy",
                    options=[
                        {"label": "SMA Crossover", "value": "sma_crossover"},
                        {"label": "EMA Crossover", "value": "ema_crossover"},
                        {"label": "ML Trend Predictor", "value": "ml_trend"},
                    ],
                    value="sma_crossover",
                    style={"backgroundColor": "#1a1a2e", "color": "#000"},
                ),
            ], style={"flex": "1", "minWidth": "180px"}),

            # Symbol
            html.Div([
                html.Label("Symbol", style={"fontSize": "12px", "color": "#888"}),
                dcc.Dropdown(
                    id="bt-symbol",
                    options=[
                        {"label": "BTC/USDT", "value": "BTCUSDT"},
                        {"label": "ETH/USDT", "value": "ETHUSDT"},
                        {"label": "SOL/USDT", "value": "SOLUSDT"},
                        {"label": "BNB/USDT", "value": "BNBUSDT"},
                    ],
                    value="BTCUSDT",
                    style={"backgroundColor": "#1a1a2e", "color": "#000"},
                ),
            ], style={"flex": "1", "minWidth": "150px"}),

            # Start date
            html.Div([
                html.Label("Start Date", style={"fontSize": "12px", "color": "#888"}),
                dcc.Input(
                    id="bt-start-date",
                    type="text",
                    value="01 January 2021",
                    style={
                        "width": "100%", "padding": "8px",
                        "backgroundColor": "#1a1a2e", "color": "#e0e0e0",
                        "border": "1px solid #333", "borderRadius": "4px",
                    },
                ),
            ], style={"flex": "1", "minWidth": "180px"}),

            # Run button
            html.Div([
                html.Label("\u00a0", style={"fontSize": "12px"}),
                html.Button(
                    "Run Backtest",
                    id="bt-run-button",
                    n_clicks=0,
                    style={
                        "width": "100%", "padding": "8px 20px",
                        "backgroundColor": "#0f3460", "color": "#fff",
                        "border": "none", "borderRadius": "4px",
                        "cursor": "pointer", "fontSize": "14px",
                    },
                ),
            ], style={"flex": "0.7", "minWidth": "140px"}),
        ], style={"display": "flex", "gap": "15px", "marginBottom": "25px", "flexWrap": "wrap"}),

        # Loading indicator
        dcc.Loading(
            id="bt-loading",
            type="circle",
            children=[
                # Results section
                html.Div(id="bt-results", children=[
                    html.P("Configure and run a backtest to see results.",
                           style={"color": "#888", "textAlign": "center", "padding": "60px"}),
                ]),
            ],
        ),
    ])
