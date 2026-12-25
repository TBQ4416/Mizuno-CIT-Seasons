// Replacing minecraft:replaceable skips onBreak. Index every occupied cell
// while its display is loaded, including sections away from the actor.
const owners = new Map();
const key = (dim,x,y,z) => dim.id+"/"+x+"/"+y+"/"+z;

export function unwatch(view) {
    if (!view?.cells) return;
    for (const k of view.cells) if (owners.get(k) === view) owners.delete(k);
}

export function watch(view, pos, height, type, cleanup) {
    view.cells = [];
    view.type = type;
    view.cleanup = cleanup;
    for (let i=0; i<Math.abs(height); i++) {
        const k = key(view.dim,pos.x,pos.y+i*Math.sign(height),pos.z);
        // A new projected model may take over the old plant's cell before
        // playerPlaceBlock runs. Retire the previous owner before overwriting it.
        const previous = owners.get(k);
        if (previous && previous !== view && previous.type !== type) previous.cleanup();
        view.cells.push(k);
        owners.set(k,view);
    }
}

export function covered({block}) {
    if (!owners.size) return;
    const view = owners.get(key(block.dimension,block.x,block.y,block.z));
    // onPlace may have installed the new display before playerPlaceBlock.
    if (view && view.type !== block.typeId) view.cleanup();
}
