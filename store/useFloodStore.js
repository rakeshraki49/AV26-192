import { create } from 'zustand'

export const useFloodStore = create((set) => ({
    selectedStreet: null,
    activeFilters: [],
    mapInstance: null,
    scoreData: null,
    appliedFixes: [],
    isScoring: false,

    setSelectedStreet: (street) => set({ selectedStreet: street }),
    setMapInstance: (map) => set({ mapInstance: map }),
    setScoreData: (score) => set({ scoreData: score }),
    setIsScoring: (val) => set({ isScoring: val }),
    toggleFix: (fix) => set((state) => ({
        appliedFixes: state.appliedFixes.includes(fix)
            ? state.appliedFixes.filter(f => f !== fix)
            : [...state.appliedFixes, fix]
    })),
    setActiveFilters: (filters) => set({ activeFilters: filters }),
}))