import { players } from "./playerOnline.ts";

export function sendChallenge(from: string, to: string) {
  const toSocket = players.get(to);

  // Nếu người bị thách không online
  if (!toSocket) {
    return {
      command: "server_response",
      body: {
        success: false,
        message: `${to} hiện không online.`,
      },
    };
  }

  // Gửi lời thách đấu cho người kia (B)
  toSocket.write(
    JSON.stringify({
      command: "receive_challenge",
      body: {
        from: from,
      }
    }) + "\n"
  );

  // Gửi phản hồi cho người gửi (A)
  return {
    command: "server_response",
    body: {
      message: `Đã gửi lời thách đấu đến ${to}`,
    },
  };
}

export function responseChallenge(body: { from: string; to: string; accept: boolean }) {
  const toSocket = players.get(body.to);
  if(body.accept) {
    toSocket?.write(
      JSON.stringify({
        command: "challenge_response",
        body: {
          accept: true,
          message: `${body.from} đã chấp nhận lời thách đấu của bạn!`,
          from: body.from
        }
      }) + "\n"
    )

    return {
      command: "challenge_response",
      body: {
        accept: true,
        message: `Bạn đã chấp nhận lời thách đấu từ ${body.from}!`
      }
    }
  } else {
    toSocket?.write(
      JSON.stringify({
        command: "challenge_response",
        body: {
          accept: false,
          message: `${body.from} đã từ chối lời thách đấu của bạn!`
        }
      }) + "\n"
    )

    return {
      command: "challenge_response",
      body: {
        accept: false,
        message: `Bạn đã từ chối lời thách đấu từ ${body.from}!`
      }
    }
  }
}

export function startGame(player1: string, player2: string, first_turn: string) {
  const player1Socket = players.get(player1);
  const player2Socket = players.get(player2);

  player1Socket?.write(
    JSON.stringify({
      command: "start_game",
      body: {
        player1: player1,
        player2: player2,
        first_turn: first_turn
      }
    }) + "\n"
  );

  player2Socket?.write(
    JSON.stringify({
      command: "start_game",
      body: {
        player1: player1,
        player2: player2,
        first_turn: first_turn
      }
    }) + "\n"
  );

}
