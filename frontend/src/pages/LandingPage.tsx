import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { CircuitBoard, Moon, Sun, ShieldCheck, FileCode2, Activity, Layers } from "lucide-react";
import { useThemeStore } from "@/stores/themeStore";
import { useAuthStore } from "@/stores/authStore";
import { Button, Textarea } from "@/components/ui/primitives";

const EXAMPLES = [
  {
    title: "Automatic streetlight",
    prompt:
      "Create an automatic streetlight system using Arduino Uno and an LDR. Turn on an LED when the surrounding environment becomes dark.",
  },
  {
    title: "Smart irrigation",
    prompt:
      "Create an automatic irrigation system using Arduino Uno. Monitor soil moisture and automatically turn on a water pump when the soil becomes dry. Show the moisture level on an LCD and provide manual control.",
  },
  {
    title: "Parking sensor",
    prompt:
      "Build an ultrasonic distance monitor using Arduino Uno and HC-SR04 with an OLED display and active buzzer warning when an object is close.",
  },
  {
    title: "Climate monitor",
    prompt:
      "Build a temperature and humidity monitor using Arduino Nano, DHT22 sensor, and an OLED SSD1306 display with a buzzer alert.",
  },
];

export const LandingPage: React.FC = () => {
  const [prompt, setPrompt] = useState(EXAMPLES[0].prompt);
  const { theme, toggleTheme } = useThemeStore();
  const { token } = useAuthStore();
  const navigate = useNavigate();

  const handleLaunch = (e: React.FormEvent) => {
    e.preventDefault();
    const target = `/new?prompt=${encodeURIComponent(prompt.trim())}`;
    navigate(token ? target : `/auth?next=${encodeURIComponent(target)}`);
  };

  return (
    <div className="min-h-screen bg-bg-base text-text-primary flex flex-col">
      <header className="border-b border-border-subtle bg-bg-surface">
        <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-4 lg:px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded border border-border-strong bg-bg-elevated text-accent-primary">
              <CircuitBoard className="h-4 w-4" />
            </div>
            <span className="font-display text-sm font-semibold tracking-tight">Prompt-to-Circuit AI</span>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={toggleTheme}
              title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
              className="flex h-8 w-8 items-center justify-center rounded-md border border-border-subtle bg-bg-elevated text-text-secondary hover:text-text-primary"
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <Link to={token ? "/dashboard" : "/auth"}>
              <Button variant={token ? "primary" : "secondary"} size="sm">
                {token ? "Open workspace" : "Sign in"}
              </Button>
            </Link>
          </div>
        </div>
      </header>

      {/* Main Drafting Hero */}
      <section className="border-b border-border-subtle bg-bg-surface">
        <div className="mx-auto max-w-7xl px-4 py-16 lg:px-6 lg:py-24 grid grid-cols-1 lg:grid-cols-12 gap-12 items-start">
          <div className="lg:col-span-6 space-y-6">
            <h1 className="font-display text-4xl sm:text-5xl font-bold tracking-tight leading-[1.08] text-text-primary">
              Describe your hardware idea. Get a complete circuit, firmware, and engineering project.
            </h1>
            <p className="text-base text-text-secondary max-w-[58ch] leading-relaxed">
              Prompt-to-Circuit AI connects natural-language planning to verified component ratings,
              deterministic pin allocation, KiCad schematics, interactive wiring graphs, Arduino CLI
              compilation, and ngspice simulation where supported.
            </p>
            <div className="flex flex-wrap gap-3 text-xs text-text-muted pt-1">
              <span className="rounded border border-border-subtle bg-bg-base px-2.5 py-1">Arduino Uno, Nano, Mega, Leonardo</span>
              <span className="rounded border border-border-subtle bg-bg-base px-2.5 py-1">Canonical HPS v1.0</span>
              <span className="rounded border border-border-subtle bg-bg-base px-2.5 py-1">KiCad, SKiDL, ngspice</span>
            </div>
          </div>

          <div className="lg:col-span-6">
            <form
              onSubmit={handleLaunch}
              className="rounded-md border border-border-strong bg-bg-base p-5 space-y-4"
            >
              <div className="flex items-center justify-between text-xs font-medium text-text-secondary">
                <span>Describe what to build</span>
                <span className="font-mono text-text-muted">HPS v1.0</span>
              </div>
              <Textarea
                rows={4}
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                placeholder="Describe sensors, actuators, target board, and expected behavior..."
                className="text-sm leading-relaxed"
              />
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex flex-wrap gap-1.5">
                  {EXAMPLES.map((ex) => (
                    <button
                      key={ex.title}
                      type="button"
                      onClick={() => setPrompt(ex.prompt)}
                      className="rounded border border-border-subtle bg-bg-surface px-2.5 py-1 text-[11px] text-text-secondary hover:text-text-primary hover:border-accent-primary transition-colors"
                    >
                      {ex.title}
                    </button>
                  ))}
                </div>
                <Button type="submit" size="md">
                  Generate circuit
                </Button>
              </div>
            </form>
          </div>
        </div>
      </section>

      {/* Core Engineering Pillars */}
      <section className="mx-auto max-w-7xl w-full px-4 py-16 lg:px-6 space-y-8">
        <div className="max-w-2xl space-y-2">
          <h2 className="font-display text-2xl sm:text-3xl font-bold tracking-tight text-text-primary">
            One specification powers every artifact
          </h2>
          <p className="text-sm text-text-secondary leading-relaxed">
            Schematics, pin-to-pin wiring tables, bills of materials, firmware constants, and assembly
            instructions are all generated from the same versioned hardware specification.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 border border-border-subtle divide-y md:divide-y-0 md:divide-x divide-border-subtle bg-bg-surface rounded-md overflow-hidden">
          {[
            {
              icon: Layers,
              title: "Verified parts database",
              body: "Operating voltages, current budgets, pin maps, and datasheet links grounded in real specs.",
            },
            {
              icon: ShieldCheck,
              title: "Electrical rule checks",
              body: "Checks rail compatibility, pin conflicts, ground returns, LED resistors, and load isolation.",
            },
            {
              icon: FileCode2,
              title: "Editable source exports",
              body: "Exports KiCad schematics, SKiDL Python scripts, Arduino C++ sketches, BOM CSV, and ZIP archives.",
            },
            {
              icon: Activity,
              title: "Real compile and simulation",
              body: "Runs arduino-cli and ngspice directly on your machine and clearly flags unsupported modules.",
            },
          ].map((item) => {
            const Icon = item.icon;
            return (
              <div key={item.title} className="p-5 space-y-2">
                <Icon className="h-4 w-4 text-accent-primary" />
                <h3 className="font-display text-sm font-semibold text-text-primary">{item.title}</h3>
                <p className="text-xs text-text-secondary leading-relaxed">{item.body}</p>
              </div>
            );
          })}
        </div>
      </section>

      <footer className="mt-auto border-t border-border-subtle bg-bg-surface py-6">
        <div className="mx-auto max-w-7xl px-4 lg:px-6 flex flex-wrap items-center justify-between gap-4 text-xs text-text-muted">
          <span>Prompt-to-Circuit AI</span>
          <span>Verify component ratings and wiring before energizing physical hardware.</span>
        </div>
      </footer>
    </div>
  );
};
