import pytest

from vid_down.core.errors import InvalidInput
from vid_down.core.netguard import ensure_public
from vid_down.text import messages as M

pytestmark = pytest.mark.anyio


def resolver(mapping):
    async def resolve(host):
        if host not in mapping:
            raise OSError("no such host")
        return mapping[host]
    return resolve


@pytest.mark.parametrize("url", [
    "http://192.168.1.1/admin", "http://10.0.0.5:8080/", "http://172.16.3.4/x", "http://127.0.0.1/",
    "http://localhost:8081/bot", "http://[::1]/", "http://169.254.169.254/latest/meta-data",
    "http://router.local/", "http://nas.lan/files", "http://0.0.0.0/", "http://printer.home/"])
async def test_local_addresses_refused(url):
    with pytest.raises(InvalidInput) as e:
        await ensure_public(url, resolve=resolver({}))
    assert e.value.user_message == M.PRIVATE_NETWORK


async def test_public_hostname_allowed():
    await ensure_public("https://www.youtube.com/watch?v=1", resolve=resolver({"www.youtube.com": ["142.250.0.1"]}))


async def test_hostname_pointing_inside_is_refused():
    with pytest.raises(InvalidInput):
        await ensure_public("https://evil.example/x", resolve=resolver({"evil.example": ["8.8.8.8", "192.168.0.10"]}))


async def test_unresolvable_host_is_left_to_the_downloader():
    await ensure_public("https://does-not-exist.example/", resolve=resolver({}))
