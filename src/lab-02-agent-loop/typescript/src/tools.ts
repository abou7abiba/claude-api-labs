/**
 * The lab's tools: their definitions (shared with Python) and their implementations.
 *
 * Tool *definitions* live in ../prompts/tools.json. They are what Claude sees.
 * Tool *implementations* live here. They are what your code runs when Claude asks for a tool.
 * The weather data is fake (../data/weather.json). In a real app this would call a weather
 * API, a database, or anything else.
 */
import Anthropic from "@anthropic-ai/sdk";
import { readFileSync } from "node:fs";

const readJson = (relative: string): unknown =>
  JSON.parse(readFileSync(new URL(`../../${relative}`, import.meta.url), "utf8"));

interface WeatherData {
  current: Record<string, string>;
  forecast: Record<string, string[]>;
}
const WEATHER = readJson("data/weather.json") as WeatherData;

/** Return the tool definitions from tools.json: all of them, or only the ones named. */
export function loadTools(...names: string[]): Anthropic.Tool[] {
  const tools = readJson("prompts/tools.json") as Anthropic.Tool[];
  return tools.filter((t) => names.length === 0 || names.includes(t.name));
}

function lookup<T>(table: Record<string, T>, city: string): T {
  const key = city.split(",")[0].trim().toLowerCase(); // "Austin, TX" -> "austin"
  if (!(key in table)) {
    const known = Object.keys(table)
      .map((c) => c.replace(/\b\w/g, (ch) => ch.toUpperCase()))
      .join(", ");
    throw new Error(`No weather data for '${city}'. Known cities: ${known}.`);
  }
  return table[key];
}

export function getWeather({ city }: { city: string }): string {
  return `Weather in ${city}: ${lookup(WEATHER.current, city)}`;
}

export function getForecast({ city, days }: { city: string; days: number }): string {
  if (!(days >= 1 && days <= 3)) throw new Error(`days must be between 1 and 3, got ${days}.`);
  const forecast = lookup(WEATHER.forecast, city).slice(0, days);
  return `Forecast for ${city}:\n` + forecast.map((day, i) => `Day ${i + 1}: ${day}`).join("\n");
}

// Each function takes the tool's input object. Claude's input matches the schema because the
// tools are `strict`, so it is passed through as-is.
export const TOOL_FUNCTIONS: Record<string, (input: any) => string> = {
  get_weather: getWeather,
  get_forecast: getForecast,
};

/** Run the tool Claude asked for. Throws for unknown tools or bad input. */
export function runTool(name: string, input: unknown): string {
  const fn = TOOL_FUNCTIONS[name];
  if (!fn) throw new Error(`Unknown tool: ${name}`);
  return fn(input);
}
