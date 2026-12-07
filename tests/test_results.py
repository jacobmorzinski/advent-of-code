from aoc.results import PartResult, parse_result_lines


def test_parse_result_lines():
    parts, rest = parse_result_lines(
        "warn\n##aoc part=1 status=ok ms=12.4\n##aoc part=2 status=missing\n"
    )
    assert parts == [PartResult(1, "ok", 12.4), PartResult(2, "missing", None)]
    assert rest == "warn\n"


def test_parse_result_lines_crlf():
    parts, rest = parse_result_lines("##aoc part=1 status=wrong ms=3.0\r\noops\r\n")
    assert parts == [PartResult(1, "wrong", 3.0)]
    assert rest.strip() == "oops"
