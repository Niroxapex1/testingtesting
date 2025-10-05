from django.core.management.base import BaseCommand
from apps.ai.grammar_content_transformer import GrammarContentTransformer


class Command(BaseCommand):
    help = 'Transform Grammar data from old "rules" format to required "trainings"+"questions" schema'

    def add_arguments(self, parser):
        parser.add_argument(
            'part_id',
            type=int,
            help='The Part ID of the Grammar part to transform'
        )

    def handle(self, *args, **options):
        part_id = options['part_id']

        self.stdout.write(
            self.style.SUCCESS(f'Transforming Grammar data for Part {part_id}...')
        )

        try:
            transformer = GrammarContentTransformer()
            result = transformer.update_grammar_part_content(part_id)

            if result['status'] == 'ok':
                self.stdout.write(
                    self.style.SUCCESS(f"✅ {result['message']}")
                )

                if 'transformations_made' in result:
                    self.stdout.write(
                        self.style.SUCCESS(f"   📚 trainings transformed: {result['transformations_made']}")
                    )
                    self.stdout.write(
                        self.style.SUCCESS(f"   ❓ questions extracted: {result['questions_extracted']}")
                    )

                # Show validation results
                post_val = result.get('post_validation', {})
                if post_val.get('status') == 'VALID':
                    self.stdout.write(
                        self.style.SUCCESS("   ✅ Post-validation: PASSED")
                    )
                else:
                    self.stdout.write(
                        self.style.WARNING("   ⚠️  Post-validation: issues found")
                    )
                    for issue in post_val.get('issues', []):
                        self.stdout.write(f"      - {issue}")

            else:
                self.stdout.write(
                    self.style.ERROR(f"❌ {result.get('message', 'Unknown error')}")
                )

        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error during transformation: {str(e)}')
            )
