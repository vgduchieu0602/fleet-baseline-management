{
  description = "Standalone Fleet lab profiles";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.05";

  outputs = { self, nixpkgs }:
    let
      eachSystem = nixpkgs.lib.genAttrs [ "x86_64-linux" "aarch64-linux" ];
    in {
      packages = eachSystem (system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
          common = [ pkgs.jq pkgs.ripgrep ];
          tools = name: paths: pkgs.buildEnv {
            inherit name paths;
            pathsToLink = [ "/bin" ];
          };
        in {
          common = tools "fleet-common-a" common;
          common-b = tools "fleet-common-b" (common ++ [ pkgs.tree ]);
          web = pkgs.nginxStable;
          web-b = pkgs.nginxMainline;
          docker-client = pkgs.docker-client;
        });

      checks = eachSystem (system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
          p = self.packages.${system};
        in {
          profiles = pkgs.runCommand "fleet-profile-checks" {} ''
            test "$(${p.common}/bin/jq -nr '1+1')" = 2
            ${p.common}/bin/rg --version
            test ! -e ${p.common}/bin/tree
            ${p.common-b}/bin/tree --version
            ${p.web}/bin/nginx -v
            ${p.web-b}/bin/nginx -v
            test "${p.web.version}" != "${p.web-b.version}"
            ${p.docker-client}/bin/docker --version
            for name in dockerd containerd runc; do
              test ! -e "${p.docker-client}/bin/$name"
            done
            touch "$out"
          '';
        });
    };
}
