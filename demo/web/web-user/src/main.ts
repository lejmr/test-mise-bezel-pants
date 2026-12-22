import { stations } from "@demo/api-client";

const list = await stations("http://localhost:8000");
console.log(list);
