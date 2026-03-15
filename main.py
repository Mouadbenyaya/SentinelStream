"""
SentinelStream — Real-Time Sentiment Intelligence Platform
==========================================================

Main entry point for the application.

Commands:
    python main.py pipeline    – Start the data collection & processing pipeline
    python main.py dashboard   – Launch the Streamlit dashboard
    python main.py demo        – Start pipeline in demo mode (no API keys needed)

You can also run both pipeline + dashboard simultaneously:
    python main.py all
"""

import argparse
import asyncio
import logging
import subprocess
import sys
import os
import threading
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))


def setup_logging(level: str = "INFO") -> None:
    """Configure structured logging for the application."""
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s │ %(levelname)-8s │ %(name)-28s │ %(message)s",
        datefmt="%H:%M:%S",
    )
    # Suppress noisy third-party loggers
    for name in ["urllib3", "httpx", "asyncio"]:
        logging.getLogger(name).setLevel(logging.WARNING)


def run_pipeline(demo: bool = False) -> None:
    """Start the streaming pipeline."""
    from config.settings import Settings
    from streaming.pipeline import StreamingPipeline

    os.environ.setdefault("DATA_SOURCE", "demo" if demo else "demo")

    settings = Settings()
    if demo:
        settings.data_source = "demo"

    pipeline = StreamingPipeline(settings)

    try:
        asyncio.run(pipeline.run())
    except KeyboardInterrupt:
        logging.info("Pipeline interrupted by user")


def run_dashboard() -> None:
    """Launch the Streamlit dashboard."""
    dashboard_path = str(Path(__file__).parent / "dashboard" / "app.py")
    logging.info("Launching Streamlit dashboard…")
    subprocess.run([
        sys.executable, "-m", "streamlit", "run", dashboard_path,
        "--server.headless=true",
        "--theme.base=dark",
        "--theme.primaryColor=#818cf8",
        "--theme.backgroundColor=#0e0e1a",
        "--theme.secondaryBackgroundColor=#1e1e2f",
        "--theme.textColor=#e0e0e0",
    ])


def run_all(demo: bool = False) -> None:
    """Run pipeline and dashboard simultaneously."""
    # Start pipeline in a background thread
    pipeline_thread = threading.Thread(
        target=run_pipeline, args=(demo,), daemon=True
    )
    pipeline_thread.start()
    logging.info("Pipeline started in background thread")

    # Start dashboard in main thread (Streamlit needs it)
    run_dashboard()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="SentinelStream — Real-Time Sentiment Intelligence Platform",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py pipeline           Start the data pipeline
  python main.py dashboard          Launch the dashboard
  python main.py demo               Pipeline with synthetic data
  python main.py all                Pipeline + dashboard together
  python main.py all --demo         Pipeline (demo) + dashboard
        """,
    )

    parser.add_argument(
        "command",
        choices=["pipeline", "dashboard", "demo", "all"],
        help="Command to run",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Use demo/synthetic data (no API keys needed)",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging level",
    )

    args = parser.parse_args()
    setup_logging(args.log_level)

    logger = logging.getLogger("sentinelstream")
    logger.info("╔══════════════════════════════════════════════╗")
    logger.info("║     🛡️  SentinelStream v1.0                  ║")
    logger.info("║     Real-Time Sentiment Intelligence         ║")
    logger.info("╚══════════════════════════════════════════════╝")

    if args.command == "pipeline":
        run_pipeline(demo=args.demo)
    elif args.command == "dashboard":
        run_dashboard()
    elif args.command == "demo":
        run_pipeline(demo=True)
    elif args.command == "all":
        run_all(demo=args.demo or args.command == "demo")


if __name__ == "__main__":
    main()
