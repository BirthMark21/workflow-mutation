"""Enable `python -m workflow_mutation` by delegating to the CLI."""

from workflow_mutation.interfaces.cli.main import main

if __name__ == "__main__":
    main()
