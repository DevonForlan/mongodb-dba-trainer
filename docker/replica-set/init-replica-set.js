// 初始化 rs0 replica set。Idempotent：如果已經初始化過，直接跳過，不會報錯。
// 由 docker-compose.yml 的 mongo-init service 在三個節點都 healthy 之後自動執行一次。

const config = {
  _id: "rs0",
  members: [
    { _id: 0, host: "mongodb1:27017" },
    { _id: 1, host: "mongodb2:27017" },
    { _id: 2, host: "mongodb3:27017" },
  ],
};

try {
  const result = rs.initiate(config);
  printjson(result);
} catch (e) {
  const alreadyInitialized =
    (e.codeName && e.codeName === "AlreadyInitialized") ||
    /already initialized/i.test(e.message || "");
  if (alreadyInitialized) {
    print("rs0 already initialized — skipping.");
  } else {
    print("rs.initiate() failed: " + (e.message || e));
    throw e;
  }
}
