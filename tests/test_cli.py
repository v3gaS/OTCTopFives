from cli import build_parser


def test_parser_defaults():
    args = build_parser().parse_args([])
    assert args.dry_run is False
    assert args.once is None
    assert args.preview is False


def test_parser_dry_run_once():
    args = build_parser().parse_args(['--dry-run', '--once', 'Morning'])
    assert args.dry_run is True
    assert args.once == 'Morning'


def test_parser_preview():
    args = build_parser().parse_args(['--preview'])
    assert args.preview is True
