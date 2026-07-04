export const GAMES_META = {
  sevens: { label: "Sevens", sub: "Badam Satti", color: "#22C55E", players: "2–8 players" },
  bluff: { label: "Bluff Master", sub: "Call it or fold", color: "#EC4899", players: "2–10 players" },
  uno: { label: "UNO", sub: "Last card wins", color: "#EAB308", players: "2–10 players" },
};

export const RULES = {
  sevens: {
    objective: "Be the first player to get rid of all your cards by building sequences on the table.",
    setup: "The full 52-card deck is dealt evenly to all players. The player holding the 7 of Hearts always starts.",
    turns: [
      "On your turn, play exactly one card onto the table.",
      "A 7 opens a new suit line in the center.",
      "Once a 7 is placed, you can extend that suit up (8, 9, 10...K) or down (6, 5, 4...A) one card at a time.",
      "If you have no playable card, you must pass — the app validates this automatically.",
    ],
    special: [
      "You can never skip a turn if you have a playable card.",
      "Holding back key cards (like 6s and 8s) to block opponents is the core strategy.",
    ],
    win: "The first player to empty their hand wins the round.",
    scoring: "The winner earns points equal to the face value (A=1 … K=13) of all cards left in opponents' hands.",
  },
  bluff: {
    objective: "Get rid of all your cards — by telling the truth or bluffing your way through.",
    setup: "The full deck is dealt to all players. The first player starts a round by claiming any rank.",
    turns: [
      "On your turn: PLAY 1–4 cards face down and claim they are a rank (e.g. \"three Queens\"), CHALLENGE the previous claim, or PASS.",
      "Once a round's rank is set, every play in that round must claim the same rank.",
      "If everyone passes back to the last player, the pile is discarded and they start a fresh round.",
    ],
    special: [
      "CHALLENGE: the last played cards are revealed. If it was a bluff, the bluffer picks up the whole pile. If it was the truth, the challenger picks up the pile.",
      "When a player plays their last cards, you get one chance to challenge — if you pass or play over it, they win!",
    ],
    win: "First player to have zero cards, surviving the final challenge, wins.",
    scoring: "The winner earns 1 point per card remaining in all opponents' hands.",
  },
  uno: {
    objective: "Be the first to play all your cards. Match the top card by color or number.",
    setup: "Each player gets 7 cards. The rest form the draw pile, and one card is flipped to start the discard pile.",
    turns: [
      "On your turn, play a card matching the top card's color or value — or any Wild card.",
      "If you can't (or don't want to) play, draw one card. If it's playable you may play it immediately, otherwise your turn ends.",
    ],
    special: [
      "SKIP: next player loses their turn.",
      "REVERSE: turn order flips (acts as Skip with 2 players).",
      "+2: next player draws 2 cards and is skipped.",
      "WILD: choose the new color.",
      "WILD +4: choose the color, next player draws 4 and is skipped.",
      "When you're down to one card, the table gets an automatic UNO! alert.",
    ],
    win: "First player to play their last card wins the round.",
    scoring: "Winner scores the total of opponents' cards: numbers at face value, action cards 20, wilds 50.",
  },
};
