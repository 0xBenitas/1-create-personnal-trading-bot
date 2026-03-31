"""Live trading monitor layout."""

from dash import html, dcc


def create_live_layout() -> html.Div:
    """Create the live trading monitor page."""
    return html.Div([
        html.H2("Live Monitor", style={"marginBottom": "20px"}),

        # Status bar
        html.Div([
            html.Div([
                html.Span("Status: ", style={"color": "#888"}),
                html.Span("Stopped", id="live-status", style={"color": "#ff6b6b", "fontWeight": "bold"}),
            ]),
            html.Div([
                html.Span("Strategy: ", style={"color": "#888"}),
                html.Span("--", id="live-strategy-name"),
            ]),
            html.Div([
                html.Span("Symbol: ", style={"color": "#888"}),
                html.Span("--", id="live-symbol"),
            ]),
            html.Div([
                html.Span("Last Signal: ", style={"color": "#888"}),
                html.Span("--", id="live-last-signal"),
            ]),
        ], style={
            "display": "flex", "gap": "30px",
            "backgroundColor": "#1a1a2e", "borderRadius": "8px",
            "padding": "15px 20px", "border": "1px solid #333",
            "marginBottom": "25px", "flexWrap": "wrap",
        }),

        # Instructions
        html.Div([
            html.H3("How to start live trading", style={"marginBottom": "15px"}),
            html.Ol([
                html.Li("Copy .env.example to .env and add your Binance API keys"),
                html.Li("Edit config/settings.yaml to configure your strategy and symbol"),
                html.Li([
                    "Run: ",
                    html.Code("python main.py live --strategy sma_crossover",
                              style={"backgroundColor": "#0f3460", "padding": "2px 6px", "borderRadius": "3px"}),
                ]),
                html.Li("The bot will execute trades every hour based on your strategy"),
            ], style={"color": "#bbb", "lineHeight": "2"}),

            html.Div([
                html.P("Available strategies:", style={"color": "#888", "marginTop": "20px", "marginBottom": "10px"}),
                html.Ul([
                    html.Li([html.Code("sma_crossover"), " - SMA 200/600 Golden/Death Cross"]),
                    html.Li([html.Code("ema_crossover"), " - EMA 13/38 + Stop Loss 2% / Take Profit 10%"]),
                    html.Li([html.Code("ml_trend"), " - ML trend prediction (train first with ", html.Code("python main.py train"), ")"]),
                ], style={"color": "#bbb", "lineHeight": "2"}),
            ]),
        ], style={
            "backgroundColor": "#1a1a2e", "borderRadius": "8px",
            "padding": "25px", "border": "1px solid #333",
        }),
    ])
