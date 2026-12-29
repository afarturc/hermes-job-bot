# Hermes plus the LaTeX packages that the CV template needs.
FROM nousresearch/hermes-agent:latest
USER root
# texlive-fonts-extra takes 1.7 GB. In the same layer, keep only the fonts the template uses.
RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      texlive-latex-base texlive-latex-recommended texlive-latex-extra texlive-pictures texlive-fonts-extra \
 && dpkg -L texlive-fonts-extra | grep '/texmf-dist/fonts/' \
      | grep -vE '/(roboto|lato|fontawesome5|simpleicons|academicons)(/|$)' \
      | while read -r f; do [ -f "$f" ] && rm -f "$f"; done; true \
 && rm -rf /usr/share/doc/texlive* /usr/share/texlive/texmf-dist/doc /var/lib/apt/lists/* \
 && mktexlsr >/dev/null 2>&1 \
 && kpsewhich roboto.sty lato.sty fontawesome5.sty pdfx.sty
