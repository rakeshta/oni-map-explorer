export interface WorldGen {
  version(): Promise<string>;
  generate(coordinate: string, acceptRewritten: boolean): Promise<string>;
  clusters(): Promise<string>;
}

export interface SeedStore {
  list(): Promise<string>;
  load(id: string): Promise<string | null>;
  save(id: string, document: string): Promise<void>;
  delete(id: string): Promise<void>;
}
