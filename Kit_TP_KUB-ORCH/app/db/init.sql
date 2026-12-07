-- Schéma et données initiales de la base du Catalogue (exécuté au premier démarrage de PostgreSQL)
CREATE TABLE IF NOT EXISTS formation (
  code        varchar(10)   PRIMARY KEY,
  titre       varchar(200)  NOT NULL,
  prix        numeric(10,2) NOT NULL,
  duree_jours integer       NOT NULL
);
INSERT INTO formation (code, titre, prix, duree_jours) VALUES
  ('ANS01', 'Ansible : automatiser l''exploitation', 1690, 3),
  ('DOC01', 'Docker : les fondamentaux', 1490, 2),
  ('HLM01', 'Helm : empaqueter ses applications', 990, 1),
  ('K8S01', 'Kubernetes : orchestrer ses conteneurs', 2100, 3)
ON CONFLICT (code) DO NOTHING;
