# Independent replication, written from the rules only (plan section 4-5, prereg-part2, config/themes.json).
suppressMessages(library(mgcv)); library(parallel)
P <- "../../../"
D <- read.csv(paste0(P,"data/derived/dataset_dev.csv"), check.names=FALSE)
G <- read.csv(paste0(P,"data/derived/geo_2002.csv"))
D <- merge(D, G[,c("muni_2002","dist_capital_km","dist_frontera_mx_km")], by="muni_2002")
D <- D[order(D$muni_2002),]
stopifnot(nrow(D)==266, length(unique(D$departamento))==18, sum(D$hogares)==2835795, sum(D$hogares_emig_2008_2018)==108601)
# config/themes.json, transcribed by hand (no JSON package installed)
r <- function(num, den) rowSums(D[,num,drop=FALSE]) / D[[den]]
TH <- list(
 Services=list(a="agua_entubada", s=cbind(
  agua_entubada=r(c("b2__chorro_uso_exclusivo","b2__chorro_varios_hogares"),"b2__total_hogares"),
  drenaje=r(c("b3__exclusivo_inodoro_drenaje","b3__compartido_inodoro_drenaje"),"b3__total_hogares"),
  sin_servicio=r("b3__no_disponen","b3__total_hogares"),
  alumbrado=r("b4__alumbrado_electrico","b4__total_hogares"),
  lena=r("b4__cocina_lena","b4__total_hogares"),
  basura=r(c("c2__servicio_municipal","c2__servicio_privado"),"c2__total_hogares"))),
 Housing=list(a="piso_tierra", s=cbind(
  piso_tierra=r("d5__tierra","d5__total_viviendas"),
  pared_block=r(c("d3__block","d3__concreto","d3__ladrillo"),"d3__total_viviendas"),
  pared_adobe=r("d3__adobe","d3__total_viviendas"),
  techo_lamina=r("d4__lamina_metalica","d4__total_viviendas"),
  techo_concreto=r("d4__concreto","d4__total_viviendas"),
  propietario=r("b1__en_propiedad","b1__total_hogares"))),
 Education=list(a="alfabeta", s=cbind(
  alfabeta=r("a4__alfabeta_total","a4__pob_7mas_total"),
  sin_esc=r("a4__esc_ninguno","a4__pob_7mas_total"),
  media=r(c("a4__esc_media_1_3","a4__esc_media_4_7","a4__esc_superior"),"a4__pob_7mas_total"),
  asiste=r(c("a5__asist_publico","a5__asist_privado"),"a5__asist_total_7mas"))),
 Farm=list(a="agricultura", s=cbind(
  agricultura=r("a8__r01_agricultura_caza_silvicultura_pesca","a8__total"),
  calificados=r("a9__o06_agricultores_calificados","a9__total"),
  cuenta_propia=r("a7__cuenta_propia","a7__categoria_total"),
  familiar=r("a7__familiar_no_remunerado","a7__categoria_total"))),
 Labour=list(a="tasa_actividad", s=cbind(
  tasa_actividad=r("a7__activa_total","a4__pob_7mas_total"),
  act_mujeres=r("a7__activa_mujeres","a4__mujeres"),
  desempleo=r(c("a6__desocupada_primera_vez","a6__desocupada_trabajo_antes"),"a6__pea_total"))),
 Age=list(a="tamano_hogar", s=cbind(
  e15_17=r("a1__edad_15_17","a1__poblacion_total"),
  e18_59=r("a1__edad_18_59","a1__poblacion_total"),
  razon=r("a1__hombres","a1__mujeres"),
  tamano_hogar=r("d1__poblacion_particulares","c2__total_hogares"))))
RAW <- cbind(urbana=r("a1__urbana","a1__poblacion_total"), maya=r("a2__pert_maya","a2__poblacion_total"),
  idioma_maya=r("a2__idioma_maya","a2__idioma_total_3mas"), previa=D$emig_previa_1992_2002_pct,
  dist_frontera=D$dist_frontera_mx_km, dist_capital=D$dist_capital_km)
stopifnot(!anyNA(RAW), !anyNA(do.call(cbind,lapply(TH,`[[`,"s"))))
# GUESS 1: PCA on z-scored shares (correlation matrix). GUESS 2: SD divides by n-1 (R's sd).
zsc <- function(X, fit) sweep(sweep(X,2,colMeans(X[fit,,drop=FALSE])),2,apply(X[fit,,drop=FALSE],2,sd),"/")
indices <- function(fit, info=FALSE) {   # 12 inputs, z-scored on the fit rows
  ev <- c(); pc <- sapply(names(TH), function(t){ Z <- zsc(TH[[t]]$s, fit); e <- eigen(cor(Z[fit,]))
    v <- e$vectors[,1]; if (v[match(TH[[t]]$a, colnames(Z))]<0) v <- -v; ev[t] <<- e$values[1]/sum(e$values); drop(Z %*% v)})
  X <- zsc(cbind(pc, RAW), fit); if (info) attr(X,"ev") <- ev; X }
INP <- c(names(TH), colnames(RAW))
k <- D$hogares_emig_2008_2018; N <- D$hogares; dep <- factor(D$departamento)
elogit <- log((k+.5)/(N-k+.5)); obs <- k/N
