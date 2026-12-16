const registration = document.querySelector("#registration");
const sessionLabel = document.querySelector("#session");
const result = document.querySelector("#result");
const selfTest = document.querySelector("#self-test");
const selfTestStatus = document.querySelector("#self-test-status");
const testChallenge = "BC-05H-BROWSER";
const name = "connector_ping";
const schema = {
  type: "object",
  properties: {
    challenge: { type: "string", pattern: "^[A-Za-z0-9_-]{1,64}$" },
  },
  required: ["challenge"],
  additionalProperties: false,
};

let lifetime;

async function register() {
  const controller = new AbortController();
  lifetime = controller;
  const context = document.modelContext;
  selfTest.disabled = true;
  result.textContent = "Bu sekmede henüz çağrı yok.";
  selfTestStatus.textContent = "";
  if (!isSecureContext || window.top !== window) {
    registration.textContent = "Güvenli bir üst düzey sekme gerekli.";
    return;
  }
  const session = crypto.randomUUID();
  sessionLabel.textContent = session;
  if (typeof context?.registerTool !== "function") {
    registration.textContent = "Bu tarayıcı WebMCP kayıt API’sini sunmuyor.";
    return;
  }

  let calls = 0;
  try {
    await context.registerTool({
      name,
      description: "Echo a synthetic challenge and return a receipt from this tab. Contains no Blender data.",
      inputSchema: schema,
      annotations: { readOnlyHint: true },
      async execute(input, { signal } = {}) {
        controller.signal.throwIfAborted();
        signal?.throwIfAborted();
        if (!input || typeof input !== "object" || Array.isArray(input)
            || !Object.hasOwn(input, "challenge") || Object.keys(input).length !== 1
            || typeof input.challenge !== "string" || !input.challenge.length
            || input.challenge.length > 64 || /[^A-Za-z0-9_-]/.test(input.challenge)) {
          throw new TypeError("Expected one synthetic challenge of 1–64 ASCII letters, digits, underscores or hyphens.");
        }
        const response = {
          status: "ok",
          challenge: input.challenge,
          transport: "webmcp",
          receipt: crypto.randomUUID(),
          session,
          call: ++calls,
        };
        result.textContent = JSON.stringify(response, null, 2);
        return response;
      },
    }, { signal: controller.signal });
    if (controller.signal.aborted) return;
    registration.textContent = "connector_ping tarayıcıya kaydedildi.";
    selfTest.disabled = typeof context.getTools !== "function" || typeof context.executeTool !== "function";
  } catch (error) {
    if (!controller.signal.aborted) {
      registration.textContent = `WebMCP kaydı başarısız (${error.name}).`;
    }
  }
}

selfTest.addEventListener("click", async () => {
  const controller = lifetime;
  selfTest.disabled = true;
  try {
    const context = document.modelContext;
    const tools = await context.getTools();
    const [tool] = tools;
    if (tools.length !== 1 || tool.name !== name || tool.origin !== location.origin) {
      throw new Error("Unexpected WebMCP tool list");
    }
    const args = { challenge: testChallenge };
    const raw = await context.executeTool(tool, args, { signal: controller.signal });
    const response = typeof raw === "string" ? JSON.parse(raw) : raw;
    if (response?.status !== "ok" || response.challenge !== testChallenge
        || response.session !== sessionLabel.textContent || !response.receipt
        || response.receipt !== JSON.parse(result.textContent).receipt) {
      throw new Error("Unexpected WebMCP response");
    }
    if (!controller.signal.aborted) {
      selfTestStatus.textContent = "Tarayıcı keşfi ve araç çağrısı geçti (BC-05H-BROWSER).";
    }
  } catch (error) {
    if (!controller.signal.aborted) {
      selfTestStatus.textContent = `Tarayıcı testi başarısız (${error.name}).`;
    }
  } finally {
    if (!controller.signal.aborted) selfTest.disabled = false;
  }
});

addEventListener("pagehide", () => lifetime.abort());
addEventListener("pageshow", event => {
  if (event.persisted) void register();
});
void register();
