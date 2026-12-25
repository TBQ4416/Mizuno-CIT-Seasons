// Test the actual theatre controller with a deterministic clock. No client audio
// is produced here. The packaged track and event are checked in noel_delivery.py.
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const filename = path.join(__dirname, "noel_show.js");
const source = fs.readFileSync(filename, "utf8").replace(/^import .*$/gm, "").replace(/^export /gm, "");
const event = "seasons:ballroom", seconds = 144;
const players = [], properties = new Map(), timers = new Set(), warnings = [];
const world = {
    getAllPlayers: () => players,
    getDimension: () => ({getBlock: () => ({typeId:"minecraft:air"})}),
    getDynamicProperty: key => properties.get(key),
    setDynamicProperty: (key, value) => properties.set(key, value)
};
const system = {
    currentTick: 0,
    runInterval(fn) { timers.add(fn); return fn; },
    runTimeout(fn, delay) {
        const timeout = this.runInterval(() => {
            if (--delay > 0) return;
            this.clearRun(timeout);
            fn();
        });
        return timeout;
    },
    clearRun(fn) { timers.delete(fn); }
};
function tick(n) {
    for (let i = 0; i < n; i++) {
        system.currentTick++;
        for (const fn of [...timers]) fn();
    }
}
const show = vm.runInNewContext(source + "\n;({enterHall, leaveHall, perform, phase, theatreGain})", {
    SCORE:{cells:[[0,70,-175]], blocks:["minecraft:air"], base:[0],
        runs:[[],[],[]], durations:[0, seconds*20, 80]},
    world, system, Date:{now: () => system.currentTick*50}, dance(){},
    MolangVariableMap:class { setFloat(){} }, BlockPermutation:{resolve:name => name},
    console:{warn:msg => warnings.push(msg)}
}, {filename});

function spectator(id, level, z = -157) {
    const p = {
        id, isValid:true, dimension:{id:"minecraft:overworld"}, location:{x:0,y:71,z},
        level, attempts:0, sounds:[], stopMusic(){}, onScreenDisplay:{setActionBar(){}}, spawnParticle(){},
        getDynamicProperty(key) { if (key === "seasons:volume") return this.level; },
        playSound(soundEventId, options) {
            this.attempts++;
            if (this.fail) throw Error("audio unavailable");
            let origin = system.currentTick;
            const position = () => (system.currentTick-origin)/20;
            const sound = {
                id:id+"-"+this.attempts, soundEventId, volume:options.volume, stopped:false,
                durationInfo:{duration:seconds, getPlaybackPosition:position,
                    get isActive() { return !sound.stopped && position() < seconds; }},
                stop() { this.stopped = true; },
                seekTo(time) { origin = system.currentTick-time*20; },
                setVolume(value) { this.volume = value; }
            };
            this.sounds.push(sound);
            return sound;
        }
    };
    players.push(p);
    return p;
}

const first = spectator("first", 40), second = spectator("second", 70);
const muted = spectator("muted", 0), outside = spectator("outside", 80, -131);
first.fail = true;
for (const p of [first, second, muted]) show.enterHall(p);
tick(20);
assert.equal(show.phase(), -1);
assert(players.every(p => !p.attempts), "entering a quiet theatre started music");
show.perform(second);
tick(3);
assert.equal(first.attempts, 1);
tick(17);
assert.equal(first.attempts, 2, "expected just one retry");
assert.equal(warnings.length, 1, "missing playback warning");
assert.equal(show.phase(), 1, "one listener cancelled the whole show");
assert.equal(second.sounds.length, 1);
const opening = second.sounds[0];
assert.equal(opening.soundEventId, event);
assert.equal(opening.volume, .70);
assert(opening.durationInfo.isActive);
second.level = 25;
show.theatreGain(second);
assert.equal(opening.volume, .25, "volume change missed the active sound");
show.perform(second);
tick(10);
assert.equal(second.attempts, 1, "a second click started another copy");
second.location.z = -131;
show.leaveHall(second);
assert(opening.stopped, "a listener carried the dance track outside");
tick(10);
second.location.z = -157;
show.enterHall(second);
const rejoined = second.sounds.at(-1);
assert.equal(rejoined.durationInfo.getPlaybackPosition(), 2);
assert(rejoined.durationInfo.isActive, "returning listener missed the show");
second.level = 0;
show.theatreGain(second);
assert(rejoined.stopped, "mute failed");
tick(20);
second.level = 35;
show.theatreGain(second);
const resumed = second.sounds.at(-1);
assert.equal(resumed.durationInfo.getPlaybackPosition(), 3);
assert.equal(resumed.volume, .35);
assert(resumed.durationInfo.isActive);
show.perform(first, true);
tick(10);
assert.equal(show.phase(), -1);
assert(resumed.stopped, "cancel missed a listener who joined mid-show");

show.perform(first);
tick(3);
first.fail = false;
assert.equal(first.sounds.length, 0);
tick(1);
assert.equal(first.sounds.length, 1);
assert.equal(first.sounds[0].durationInfo.getPlaybackPosition(), .2, "retry out of sync");
assert.equal(second.sounds.length, 4);
assert.equal(first.sounds[0].volume, .40);
assert(second.sounds.at(-1).durationInfo.isActive);
show.perform(first, true);
tick(10);
assert.equal(show.phase(), -1);
assert([first,second].every(p => p.sounds.at(-1).stopped), "cancel left an active track");

first.fail = true;
show.perform(second);
show.perform(second, true);
first.fail = false;
tick(10);
assert.equal(first.sounds.length, 1, "pending retry restarted a cancelled show");
show.perform(second);
tick(seconds*20-1);
assert.equal(second.sounds.length, 6);
assert(second.sounds.at(-1).durationInfo.isActive, "music ended early");
tick(81);
assert.equal(show.phase(), -1);
assert.equal(timers.size, 0);
assert.equal(muted.attempts, 0, "muted listener received music");
assert.equal(outside.attempts, 0, "music reached a different district");
assert(!players.some(p => p.sounds.some(s => s.durationInfo.isActive)), "music after curtain call");
assert.equal(warnings.length, 1, "unexpected controller errors");
console.log("Theatre audio OK: manual start, per-player retry, volume, mute, return, sync, cancel and replay");
