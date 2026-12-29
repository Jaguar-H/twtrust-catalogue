import { createAgent } from "fictional-sdk"

export const router = createAgent({
  name: "Inbox router",
  scope: "Routes tickets by topic",
  data_consumed: "Ticket subject",
  output: "Queue name",
  model: "fictional-chat"
})
