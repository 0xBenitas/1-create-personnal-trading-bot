"""Dash callbacks for the dashboard."""

from dash import Input, Output, State, html, callback_context
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src.dashboard.layouts.overview import create_overview_layout
from src.dashboard.layouts.backtest import create_backtest_layout
from src.dashboard.layouts.live import create_live_layout


def register_callbacks(app, config: dict):
    """Register all Dash callbacks."""

    # Tab navigation
    @app.callback(
        Output("tab-content", "children"),
        Input("tabs", "value"),
    )
    def render_tab(tab):
        if tab == "overview":
            return create_overview_layout()
        elif tab == "backtest":
            return create_backtest_layout()
        elif tab == "live":
            return create_live_layout()
        return create_backtest_layout()

    # Backtest execution
    @app.callback(
        Output("bt-results", "children"),
        Input("bt-run-button", "n_clicks"),
        State("bt-strategy", "value"),
        State("bt-symbol", "value"),
        State("bt-start-date", "value"),
        prevent_initial_call=True,
    )
    def run_backtest(n_clicks, strategy_name, symbol, start_date):
        if not n_clicks:
            return html.P("Configure and run a backtest.", style={"color": "#888"})

        try:
            from src.data.fetcher import fetch_historical
            from src.engine.backtester import Backtester
            from src.strategies import get_strategy

            # Get strategy
            strategy_config = config.get("strategies", {}).get(strategy_name, {})
            strategy = get_strategy(strategy_name, strategy_config)

            # Fetch data
            df = fetch_historical(symbol=symbol, start_date=start_date)

            # Run backtest
            backtester = Backtester(
                strategy=strategy,
                initial_balance=config.get("backtest", {}).get("initial_balance", 1000),
                maker_fee=config.get("risk", {}).get("maker_fee", 0.0005),
                taker_fee=config.get("risk", {}).get("taker_fee", 0.0007),
            )
            result = backtester.run(df)

            # Build results UI
            return html.Div([
                # Stats cards row
                html.Div([
                    _result_card("Final Balance", f"{result.final_balance:,.2f} USDT",
                                 "#4ecdc4" if result.total_return_pct > 0 else "#ff6b6b"),
                    _result_card("Return", f"{result.total_return_pct:+.2f}%",
                                 "#4ecdc4" if result.total_return_pct > 0 else "#ff6b6b"),
                    _result_card("Buy & Hold", f"{result.buy_hold_return_pct:+.2f}%",
                                 "#4ecdc4" if result.buy_hold_return_pct > 0 else "#ff6b6b"),
                    _result_card("Max Drawdown", f"{result.max_drawdown_pct:.2f}%", "#ff6b6b"),
                ], style={"display": "flex", "gap": "15px", "marginBottom": "20px", "flexWrap": "wrap"}),

                html.Div([
                    _result_card("Trades", str(result.num_trades), "#45b7d1"),
                    _result_card("Win Rate", f"{result.win_rate:.1f}%",
                                 "#4ecdc4" if result.win_rate > 50 else "#ff6b6b"),
                    _result_card("Avg Win", f"{result.avg_win_pct:+.2f}%", "#4ecdc4"),
                    _result_card("Avg Loss", f"{result.avg_loss_pct:.2f}%", "#ff6b6b"),
                    _result_card("Fees", f"{result.total_fees:.2f} USDT", "#888"),
                ], style={"display": "flex", "gap": "15px", "marginBottom": "25px", "flexWrap": "wrap"}),

                # Charts
                _build_charts(df, result, strategy),
            ])

        except Exception as e:
            return html.Div([
                html.P(f"Error: {str(e)}", style={"color": "#ff6b6b", "padding": "20px"}),
            ])


def _result_card(title: str, value: str, color: str) -> html.Div:
    return html.Div([
        html.P(title, style={"margin": "0", "fontSize": "11px", "color": "#888"}),
        html.H4(value, style={"margin": "5px 0 0 0", "color": color, "fontSize": "16px"}),
    ], style={
        "backgroundColor": "#1a1a2e", "borderRadius": "6px",
        "padding": "12px 16px", "border": "1px solid #333", "flex": "1", "minWidth": "120px",
    })


def _build_charts(df, result, strategy) -> html.Div:
    """Build candlestick + equity curve charts."""
    from dash import dcc

    # Candlestick with indicators
    fig = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.05,
        row_heights=[0.6, 0.4],
        subplot_titles=["Price & Indicators", "Equity Curve"],
    )

    # Candlestick
    fig.add_trace(
        go.Candlestick(
            x=df.index,
            open=df["open"],
            high=df["high"],
            low=df["low"],
            close=df["close"],
            name="Price",
            increasing_line_color="#4ecdc4",
            decreasing_line_color="#ff6b6b",
        ),
        row=1, col=1,
    )

    # Equity curve
    fig.add_trace(
        go.Scatter(
            x=result.equity_dates,
            y=result.equity_curve,
            name="Equity",
            line=dict(color="#45b7d1", width=2),
        ),
        row=2, col=1,
    )

    # Buy/Sell markers
    buys = [t for t in result.trades if t.entry_price]
    sells = [t for t in result.trades if t.exit_price]

    if buys:
        fig.add_trace(
            go.Scatter(
                x=[t.entry_time for t in buys],
                y=[t.entry_price for t in buys],
                mode="markers",
                name="Buy",
                marker=dict(symbol="triangle-up", size=10, color="#4ecdc4"),
            ),
            row=1, col=1,
        )

    if sells:
        fig.add_trace(
            go.Scatter(
                x=[t.exit_time for t in sells],
                y=[t.exit_price for t in sells],
                mode="markers",
                name="Sell",
                marker=dict(symbol="triangle-down", size=10, color="#ff6b6b"),
            ),
            row=1, col=1,
        )

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0f0f23",
        plot_bgcolor="#0f0f23",
        height=700,
        margin=dict(l=50, r=20, t=40, b=30),
        xaxis_rangeslider_visible=False,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )

    return dcc.Graph(figure=fig, style={"borderRadius": "8px"})
