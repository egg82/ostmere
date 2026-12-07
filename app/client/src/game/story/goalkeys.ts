// The text keys of the editors' goal rows (ui/mixes/goaltimes.ts; contract/goals/goal-rows.txt, "Goal rows") and of goal stints (ui/next/stint.ts;
// "Goal stints"), merged into `UI`, game/page/text.ts.
export const GOAL_ROW_KEYS = {
  goalHead: "ui.goal.head",   // the rows' first column
  goalStore: "ui.goal.store",   // "{store} {n}": a store goal, the store's title and its target
  goalStoreShare: "ui.goal.store_share",   // "{store} {n}": a goal stint until a share of a store's cap, the share's words
  goalLevel: "ui.goal.level",   // "{skill} {n}": a level goal
  goalNever: "ui.goal.never",   // a goal the rates as set do not land
  goalLimited: "ui.goal.limited",   // "{store} {n}": the dry store a card moving the goal waits on, and what comes in
  goalXp: "ui.goal.xp",   // "{n}": a level goal's own line
  storeFullNow: "ui.store.full_now",   // a store already at its cap that the edit still feeds (ui/mixes/storetimes.ts)
  storeSteady: "ui.store.steady",   // a store the rates as set leave where it is (ui/mixes/storetimes.ts)
  storeEmpty: "ui.store.empty",   // a store at 0 and still falling
  stintRun: "ui.stint.run",   // the mix editor's button that lists goals to run the mix until (ui/next/stint.ts)
  stintOrUntil: "ui.stint.or_until",   // before a store goal's named shares in that list: run until the store is that full instead
  stintEntry: "ui.stint.entry",   // "{mix} until {goal}": a goal stint in Next
  stintWhich: "ui.stint.which",   // "{mix} until…": Next's Plan, once a mix is picked and its goals are listed
  stintRan: "ui.stint.ran",   // "{d}": how long a popped stint ran, in Lately
  stintLanded: "ui.stint.landed",   // "{ago}": when its goal landed, in Lately
  stintDry: "ui.stint.dry",   // "{ago}": when a stint ran out of input and the game handed the hands back, in Lately
  stintMade: "ui.stint.made",   // "{n}{store}": what the save gained in a store while the stint ran, in Lately
  stintMadeTwo: "ui.stint.made_two",   // "{n}{store}{m}{store_b}": the same for two stores
} as const;
