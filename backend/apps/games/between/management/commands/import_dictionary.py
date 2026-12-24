"""Load the Between game's dictionary and its possible secrets."""

from pathlib import Path

from django.core.management.base import BaseCommand

from apps.games.between.services import ANSWERS_FILE, DICTIONARY_FILE, import_dictionary_files


class Command(BaseCommand):
    help = "Import the Between game's dictionary and possible secrets. Safe to run again."

    def add_arguments(self, parser):
        parser.add_argument("--dictionary", type=Path, default=DICTIONARY_FILE)
        parser.add_argument("--answers", type=Path, default=ANSWERS_FILE)

    def handle(self, *args, dictionary: Path, answers: Path, **options):
        report = import_dictionary_files(dictionary, answers)
        self.stdout.write(f"{report.words} word(s) in the dictionary; {report.answers} secret(s).")
        if report.skipped:
            self.stderr.write(
                f"Skipped {len(report.skipped)} secret(s) that can't be used: "
                + ", ".join(report.skipped[:10])
            )
