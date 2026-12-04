import pytest

from patchpanel.cli.linux.hash_formats import HashFormat, HashRecord
from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.cli.linux.state import ShellState


def test_shell_can_read_the_sample_wordlist() -> None:
    shell = LinuxShell(ShellState("alice", "desk"))
    result = shell.execute("cat /usr/share/wordlists/sample.txt")
    assert result.exit_code == 0
    assert result.stdout.splitlines() == ["alder", "birch", "cedar"]


@pytest.mark.parametrize("label", ["NT", "NetNTLMv2", "krb5tgs", "md5crypt"])
def test_record_preserves_its_format_and_value(label: str) -> None:
    record = HashRecord(HashFormat(label), "sample-record")
    assert record.format.value == label
    assert record.value == "sample-record"
    assert record.value not in repr(record)


@pytest.mark.parametrize("value", ["", " ", "first\nsecond", "line\n"])
def test_record_requires_one_nonempty_line(value: str) -> None:
    with pytest.raises(ValueError, match="single nonempty"):
        HashRecord(HashFormat.NT, value)
