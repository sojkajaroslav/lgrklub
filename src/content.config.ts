import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';

const radek = z.object({ nazev: z.string(), hodnota_html: z.string() });

const zaznam = z.object({
  jmeno: z.string(),
  fotka: z.string().nullable().default(null),
  protokol_svodu: z.array(z.string()).default([]),
  aktivni: z.boolean().default(true),
  datum_pridani: z.string().optional(),
  datum_narozeni: z.string().optional(),
  poradi: z.number().optional(),
  detaily_extra_html: z.string().default(''),
  karta_extra_html: z.string().default(''),
  detaily_nadpis: z.string().nullable().default(null),
  udaje: z.array(radek).default([]),
  detaily: z.array(radek).default([]),
});

const kolekce = (base: string) =>
  defineCollection({ loader: glob({ pattern: '**/*.md', base }), schema: zaznam });

export const collections = {
  psi: kolekce('./src/content/psi'),
  feny: kolekce('./src/content/feny'),
  stanice: kolekce('./src/content/stanice'),
  'planovane-vrhy': kolekce('./src/content/planovane-vrhy'),
  'narozene-vrhy': kolekce('./src/content/narozene-vrhy'),
  aktuality: defineCollection({
    loader: glob({ pattern: '**/*.md', base: './src/content/aktuality' }),
    schema: z.object({
      titulek: z.string(),
      datum: z.string(),
      datum_text: z.string(),
      kategorie: z.string().default(''),
      perex_html: z.string().default(''),
      perex_uvod_html: z.string().default(''),
      fotka: z.string().nullable().default(null),
    }),
  }),
};
