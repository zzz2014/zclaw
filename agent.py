"""CLI entrypoint for the minimal terminal agent."""

from __future__ import annotations

import argparse
from pathlib import Path

from agent_core import TerminalAgent, load_config


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Minimal terminal agent with file tools and importable skills."
    )
    parser.add_argument(
        "--config",
        default="config.json",
        help="Path to the JSON config file. Default: config.json",
    )
    parser.add_argument(
        "--prompt",
        help="Run a single prompt and exit.",
    )
    parser.add_argument(
        "--session-id",
        help="Override session_id from config for history persistence.",
    )
    parser.add_argument(
        "--clear-history",
        action="store_true",
        help="Clear the current session history before running.",
    )
    return parser


def print_banner(agent: TerminalAgent) -> None:
    print("Minimal Python Agent")
    print("Commands: /exit, /quit, /reload-skills, /skills, /tools, /history-info, /clear-history")
    print(f"Loaded skills: {', '.join(sorted(agent.skills)) if agent.skills else '(none)'}")
    print(f"Session: {agent.history_info()['session_id']}")


def interactive_loop(agent: TerminalAgent) -> int:
    print_banner(agent)
    while True:
        try:
            user_input = input("\nYou> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye.")
            return 0

        if not user_input:
            continue
        if user_input in {"/exit", "/quit"}:
            print("Bye.")
            return 0
        if user_input == "/reload-skills":
            agent.reload_skills()
            print(f"Reloaded skills: {', '.join(sorted(agent.skills)) if agent.skills else '(none)'}")
            continue
        if user_input == "/skills":
            print(", ".join(sorted(agent.skills)) if agent.skills else "(none)")
            continue
        if user_input == "/tools":
            names = [item["function"]["name"] for item in agent.available_tools()]
            print(", ".join(names))
            continue
        if user_input == "/history-info":
            info = agent.history_info()
            print(
                f"session_id={info['session_id']}, "
                f"message_count={info['message_count']}, "
                f"persist_history={info['persist_history']}, "
                f"history_path={info['history_path']}"
            )
            continue
        if user_input == "/clear-history":
            agent.clear_history()
            print("Session history cleared.")
            continue

        try:
            answer = agent.ask(user_input)
        except Exception as exc:  # pragma: no cover - runtime safety for CLI
            print(f"Error> {exc}")
            continue
        print(f"Agent> {answer}")


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    config_path = Path(args.config).resolve()
    config = load_config(config_path)
    if args.session_id:
        config.session_id = args.session_id
    agent = TerminalAgent(
        config=config,
        workspace_root=Path.cwd(),
        config_dir=config_path.parent,
    )
    if args.clear_history:
        agent.clear_history()

    if args.prompt:
        print(agent.ask(args.prompt))
        return 0

    return interactive_loop(agent)


if __name__ == "__main__":
    raise SystemExit(main())
