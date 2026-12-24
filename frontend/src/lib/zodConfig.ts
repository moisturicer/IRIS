import { config } from "zod";

// zod 4 probes `new Function`, which violates the Content-Security-Policy on every page (IR-823). `jitless`
// skips the probe. Must be imported before any schema is built.
config({ jitless: true });
