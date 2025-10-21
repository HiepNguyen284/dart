import db from "../configs/database.ts";
import type { Message } from "../schemas.ts";
import handleLogin from "./login.ts";
import { responseChallenge, sendChallenge, startGame } from "./matchMaking.ts";
import { getListPlayerOnline } from "./playerOnline.ts";
import handleRegister from "./register.ts";
import { Socket } from "net";
import { playerThrow, rotateBoard } from "./startGame.ts";

async function handleMessage(message: Message, socket: Socket): Promise<object> {
  switch (message.command) {
    case "login": {
      return await handleLogin(db, message.body, socket);
    }

    case "register": {
      return await handleRegister(db, message.body);
    }

    case "get_online_players": {
      return getListPlayerOnline(message.body.username);
    }

    case "challenge_player": {
      return sendChallenge(message.body.from, message.body.to);
    }

    case "challenge_response": {
      return responseChallenge(message.body);
    }

    case "start_game": {
      startGame(message.body.player1, message.body.player2, message.body.first_turn);
    }

    case "player_throw": {
      return playerThrow(message.body.player, message.body.score, message.body.history_entry, message.body.opponent);
    }

    case "rotate_board": {
      return rotateBoard(message.body.angle, message.body.opponent);
    }
  }

  return {
    ok: false,
    message: "Invalid command.",
  };
}

export default handleMessage;
