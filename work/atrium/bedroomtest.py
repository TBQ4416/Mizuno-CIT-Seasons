"""Exercise the shipped warm gallery beds in a disposable server copy."""
import json
import time
from baker import Session, gallery_copy, save


def test():
    w = gallery_copy("bedroom", "Small room bed test", "bedroomtest.js")

    def run(s):
        s.command("tickingarea add -15 -60 -28 15 -54 10 bedroom true")
        time.sleep(2)
        s.command("scriptevent seasons:bedroom start")
        line = s.until("SEASONS SUCCESS ", 150)
        data = json.loads(line.split("SEASONS SUCCESS ", 1)[1])
        assert data == dict(displays=8, placed=24, locked=24, installed=24, restored=24, removed=24), data
        s.command("tickingarea remove_all")
        time.sleep(.5)
        save(s.records/"result.json", data)

    issues = Session(w, "beds").run(run)
    assert not issues, issues[:3]


if __name__ == "__main__":
    test()
