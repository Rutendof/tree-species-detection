import catalogue from "./data/trees.json";

const BY_NAME = Object.fromEntries(catalogue.map((t) => [t.name, t]));

export const allTrees = () => catalogue;
export const treeInfo = (name) => BY_NAME[name] || { name, common: name, tip: "", photos: [] };
export const photoUrl = (file) => `${import.meta.env.BASE_URL}trees/${file}`;
export const coverOf = (name) => treeInfo(name).photos[0] || null;
