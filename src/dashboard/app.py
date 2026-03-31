"""Dash web dashboard entry point."""

from dash import Dash, html, dcc

from src.dashboard.layouts.overview import create_overview_layout
from src.dashboard.layouts.backtest import create_backtest_layout
from src.dashboard.layouts.live import create_live_layout
from src.dashboard.callbacks import register_callbacks


def create_app(config: dict) -> Dash:
    """Create and configure the Dash application."""
    app = Dash(
        __name__,
        suppress_callback_exceptions=True,
        title="Crypto Trading Bot",
    )

    app.layout = html.Div([
        # Header
        html.Div([
            html.H1("Crypto Trading Bot", style={"margin": "0", "fontSize": "24px"}),
            html.P("Dashboard", style={"margin": "0", "color": "#888"}),
        ], style={"padding": "20px 30px", "borderBottom": "1px solid #333", "backgroundColor": "#1a1a2e"}),

        # Navigation tabs
        dcc.Tabs(
            id="tabs",
            value="backtest",
            children=[
                dcc.Tab(label="Backtest Lab", value="backtest"),
                dcc.Tab(label="Portfolio Overview", value="overview"),
                dcc.Tab(label="Live Monitor", value="live"),
            ],
            style={"backgroundColor": "#16213e"},
            colors={
                "border": "#333",
                "primary": "#0f3460",
                "background": "#1a1a2e",
            },
        ),

        # Page content
        html.Div(id="tab-content", style={"padding": "20px 30px"}),

        # Store config
        dcc.Store(id="config-store", data=config),
    ], style={
        "fontFamily": "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
        "backgroundColor": "#0f0f23",
        "color": "#e0e0e0",
        "minHeight": "100vh",
    })

    register_callbacks(app, config)

    return app
