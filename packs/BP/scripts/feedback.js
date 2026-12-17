// A one-shot signal for the small gallery's separate guide pack. Several
// messages between two guide updates coalesce without delaying the latest one.
export function feedback(player,text){
    if(!player)return;
    player.onScreenDisplay.setActionBar(text);
    if(player.hasTag?.("mzc_gallery_user"))player.addTag("mzc_gallery_feedback");
}
