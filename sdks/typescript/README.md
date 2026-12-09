# `@keti-nlp/kube-gpu-cloud-sdk` (`v3.2.0`)

Zero-dependency TypeScript / Node.js 20+ SDK for **Kube GPU Cloud**.

```ts
import { KubeGpuCloud } from "./index.ts";

const gpu = new KubeGpuCloud({
  baseUrl: "https://gpu.your-org.internal",
  apiKey: process.env.GPU_PLATFORM_API_KEY,
});

const roi = await gpu.planCapacityRoi({ gpu_sku: "NVIDIA-H100-80GB", gpu_count: 8, expected_utilization_pct: 80 });
console.log("Recommendation:", roi);
```
