import { Socket } from "net";
import db from "../configs/database.ts";

interface Player {
  username: string;
  score: number;
  status: string;
}

export const players = new Map<string, Socket>();

export function addPlayer(username: string, socket: Socket) {
  players.set(username, socket);
}

export function getListPlayerOnline(excludeUsername?: string) {
  const usernames = Array.from(players.keys());

  const filtered  = usernames.filter((name) => name !== excludeUsername);

  if (filtered.length === 0) return {
    type: "online_players",
    users: [],
  };

  const placeholders = filtered.map(() => "?").join(", ");
  const stmt = db.prepare(
    `SELECT username, score, status FROM users WHERE username IN (${placeholders})`
  );
  const users = stmt.all(...filtered) as Player[];

  users.sort((a, b) => b.score - a.score);

  const msg = {
    command: "online_players",
    users,
  };

  return msg;
}

export function removePlayer(socket: Socket) {
  for (const [username, s] of players.entries()) {
    if (s === socket) {
      players.delete(username);
      break;
    }
  }
}
