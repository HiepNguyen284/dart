import { players } from "./playerOnline.ts";

export function playerThrow(player: string, score: number, history_entry: string, opponent: string) {
  const opponentSocket = players.get(opponent);

  opponentSocket?.write(
    JSON.stringify({
      command: "game_update",
      body: {
        player: player,
        score: score,
        history_entry: history_entry,
        next_turn: opponent
      }
    }) + "\n"
  );

  return {
    command: "game_update",
    body: {
      player: player,
      score: score,
      history_entry: history_entry,
      next_turn: opponent
    }
  }
}

export function rotateBoard(angle: number | 0, opponent: string) {
  const opponentSocket = players.get(opponent);

  opponentSocket?.write(
    JSON.stringify({
      command: "rotate_board",
      body: {
        angle: angle
      }
    }) + "\n"
  );

  return {
    command: "rotate_board",
    body: {
      angle: angle
    }
  }
}