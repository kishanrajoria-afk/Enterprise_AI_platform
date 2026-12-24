import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { domainApi, normalizeDomainResource, projectApi } from "./client";

export const queryKeys = {
  projects: ["projects"],
  /** @param {string} domain */
  domain: (domain) => ["domain", domain],
};

/** @param {boolean} [enabled] */
export function useProjects(enabled = true) {
  return useQuery({
    queryKey: queryKeys.projects,
    queryFn: projectApi.list,
    enabled,
    select: (items) => items.map(normalizeDomainResource),
  });
}

/** @param {string} domain @param {boolean} [enabled] */
export function useDomain(domain, enabled = true) {
  return useQuery({
    queryKey: queryKeys.domain(domain),
    queryFn: () => domainApi.list(domain),
    enabled,
    select: (items) => items.map(normalizeDomainResource),
  });
}

export function useCreateProject() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: projectApi.create,
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: queryKeys.projects }),
  });
}

/** @param {string} domain */
export function useCreateDomainItem(domain) {
  const queryClient = useQueryClient();
  return useMutation({
    /** @param {{ name: string, description?: string, project_id?: string }} item */
    mutationFn: (item) => domainApi.create(domain, item),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: queryKeys.domain(domain) }),
  });
}
