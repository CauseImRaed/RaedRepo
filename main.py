#!/usr/bin/env python3
"""
MindMate Analysis Engine — Entry Point

A standalone mental-health analysis prototype for educational use.
Run: python main.py           → Interactive CLI
Run: python main.py --demo    → Run all demo scenarios
Run: python main.py --demo anxious  → Run specific scenario
Run: python main.py --help    → Show help

⚠️ This is NOT a clinical diagnostic tool.
"""
# -*- coding: utf-8 -*-
import sys
import os

# Ensure the project directory is in the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cli import run_cli
from demo import run_demo_scenario, SCENARIOS
from storage import Storage
from arabic_output import WELCOME_TEXT, print_header


def print_help():
    """Print usage help in Arabic."""
    print(WELCOME_TEXT)
    print("""
  ┌─────────────────────────────────────────────────────────┐
  │                    دليل الاستخدام                       │
  ├─────────────────────────────────────────────────────────┤
  │                                                         │
  │  python main.py                                         │
  │      → تشغيل الواجهة التفاعلية                          │
  │                                                         │
  │  python main.py --demo [scenario]                        │
  │      → سيناريو تجريبي 17 يوم (تحليل 15 يوم)           │
  │                                                         │
  │  python main.py --demo-30 [scenario]                     │
  │      → سيناريو تجريبي 32 يوم (تحليل 30 يوم شامل)      │
  │                                                         │
  │  السيناريوهات:                                          │
  │    stable    → المستخدم المستقر                        │
  │    anxious   → المستخدم القلق                          │
  │    depressed → المستخدم المكتئب                        │
  │    stressed  → المستخدم المجهد                         │
  │                                                         │
  │  python main.py --help                                  │
  │      → عرض هذه المساعدة                                │
  │                                                         │
  └─────────────────────────────────────────────────────────┘
""")


def run_all_demos(num_days: int = 17):
    """Run all demo scenarios."""
    storage = Storage()
    print(WELCOME_TEXT)
    for key in SCENARIOS:
        run_demo_scenario(key, storage, num_days=num_days)
        print()


def run_single_demo(scenario_key: str, num_days: int = 17):
    """Run a single demo scenario."""
    storage = Storage()
    print(WELCOME_TEXT)
    if scenario_key not in SCENARIOS:
        print(f"  ❌ سيناريو غير معروف: {scenario_key}")
        print(f"  السيناريوهات المتاحة: {', '.join(SCENARIOS.keys())}")
        return
    run_demo_scenario(scenario_key, storage, num_days=num_days)


def main():
    args = sys.argv[1:]

    if not args:
        run_cli()
    elif args[0] == "--help" or args[0] == "-h":
        print_help()
    elif args[0] == "--demo":
        if len(args) > 1:
            run_single_demo(args[1], num_days=17)
        else:
            run_all_demos(num_days=17)
    elif args[0] == "--demo-30":
        if len(args) > 1:
            run_single_demo(args[1], num_days=32)
        else:
            run_all_demos(num_days=32)
    else:
        print(f"  ❌ أمر غير معروف: {args[0]}")
        print_help()


if __name__ == "__main__":
    main()
