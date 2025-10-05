# from django.core.management.base import BaseCommand
# from conversations.tts import preload_tts

# class Command(BaseCommand):
#     help = "Preload Silero TTS (downloads weights if needed)."

#     def add_arguments(self, parser):
#         parser.add_argument("--force", action="store_true", help="force reload (download from internet)")

#     def handle(self, *args, **options):
#         force = bool(options.get("force"))
#         self.stdout.write(self.style.NOTICE(f"Preloading Silero TTS (force_reload={force}) ..."))
#         preload_tts(block=True, force_reload=force)
#         self.stdout.write(self.style.SUCCESS("Done."))
