# The first replicator's data code with the SD that divides by n; `run` picks the table of docs/rule-sensitivity.md.
if (!exists("run")) run <- "base"
src <- readLines("../replication/common.R"); s2 <- sub("apply(X[fit,,drop=FALSE],2,sd)", "apply(X[fit,,drop=FALSE],2,function(v) sqrt(mean((v-mean(v))^2)))", src, fixed=TRUE); stopifnot(!identical(src,s2))
if (run=="sin_divididos") { i <- grep("^stopifnot\\(nrow\\(D\\)==266", s2); stopifnot(length(i)==1); s2[i] <- "D <- D[!(D$muni_2002 %in% c(507,1302,1322,1613,1705,1708,1901)),]; stopifnot(nrow(D)==259, length(unique(D$departamento))==18)" }
eval(parse(text=s2)); if (run=="ventana_2009") k <- D$hogares_emig_2009_2018; if (run=="cota_superior") k <- D$hogares_emig_cota_sup
elogit <- log((k+.5)/(N-k+.5)); obs <- k/N; n <- nrow(D)
V <- list(Geography=c("dist_frontera","dist_capital"), Identity=c("maya","idioma_maya"), Urban="urbana", Earlier="previa", Age="Age", Education="Education", Farm="Farm", Labour="Labour", Housing="Housing", Services="Services")
A <- list(Geography=c(), Identity="Geography", Urban=c("Earlier","Geography"), Earlier=c("Geography","Identity"), Age=c("Earlier","Identity","Urban"), Education=c("Earlier","Identity","Urban"), Farm=c("Earlier","Geography","Identity","Urban"), Labour=c("Earlier","Education","Farm","Urban"), Housing=c("Earlier","Farm","Identity","Urban"), Services=c("Earlier","Identity","Urban"))
specs <- c(lapply(names(V), function(t) list(t=t,kind="main",adj=A[[t]])), list(list(t="Geography",kind="direct",adj="Earlier"), list(t="Identity",kind="direct",adj=c("Geography","Earlier"))))
edges <- function(f,cap){ e <- read.csv(paste0(P,"data/derived/",f)); e <- e[e$km<=cap & e$muni_a %in% D$muni_2002 & e$muni_b %in% D$muni_2002,]; cbind(match(e$muni_a,D$muni_2002),match(e$muni_b,D$muni_2002)) }
adjm <- function(e){ W <- matrix(0,n,n); W[e] <- 1; W[e[,2:1]] <- 1; W }
with_means <- function(s,X){ vs <- unlist(V[c(s$t,s$adj)],use.names=FALSE); d <- as.data.frame(X[,vs,drop=FALSE]); for (v in setdiff(vs,"previa")) d[[paste0("m_",v)]] <- ave(d[[v]],dep); d }
