// Initializes the rs0 replica set. Idempotent: if already initialized, it just
// skips, without raising an error. Run automatically once by the mongo-init
// service in docker-compose.yml after all three nodes become healthy.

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
