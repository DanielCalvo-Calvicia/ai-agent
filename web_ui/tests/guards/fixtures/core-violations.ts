export const usesConsole = () => console.log('x');
export const usesFetch = () => fetch('/x');
export const usesWindow = () => window.location;
export const usesDocument = () => document.title;
export const usesProcess = () => process.env.X;
export const usesTimer = () => setTimeout(() => undefined, 1);
export const usesStorage = () => localStorage.getItem('x');
export const usesCrypto = () => crypto.randomUUID();
export const usesDate = () => Date.now();
