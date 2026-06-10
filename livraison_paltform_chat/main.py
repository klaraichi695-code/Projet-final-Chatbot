#!/usr/bin/env python3
"""Point d'entrée principal - Lance la plateforme avec interface graphique."""

import sys
import threading
import time
import os


def main():
    """Fonction principale."""
    print("=" * 60)
    print("🚀 PLATEFORME DE LIVRAISON AVEC ASSISTANT IA")
    print("=" * 60)
    
    # Nettoyer les fichiers potentiellement corrompus
    try:
        # Sauvegarder et nettoyer les fichiers de lock si nécessaire
        for dir_name in ["broker_data", "offsets", "data"]:
            if os.path.exists(dir_name):
                # Vérifier les fichiers .lock
                for f in os.listdir(dir_name):
                    if f.endswith('.lock'):
                        try:
                            os.remove(os.path.join(dir_name, f))
                        except:
                            pass
    except:
        pass
    
    # Importer et démarrer la plateforme
    from platform_app import DeliveryPlatform
    
    platform = DeliveryPlatform(num_partitions=4)
    
    try:
        # Démarrer la plateforme
        platform.start()
        
        # Petite pause pour que tout se lance
        time.sleep(2)
        
        # Vérifier si on a une clé API pour l'assistant
        has_api_key = False
        try:
            from dotenv import load_dotenv
            load_dotenv()
            api_key = os.getenv("GROQ_API_KEY")
            if api_key and api_key.startswith("gsk_"):
                has_api_key = True
        except:
            pass
        
        if has_api_key:
            print("\n🖥️ Lancement de l'interface graphique avec assistant IA...")
            try:
                from gui import DeliveryPlatformApp
                app = DeliveryPlatformApp(platform)
                
                def on_closing():
                    platform.stop()
                    app.destroy()
                
                app.protocol("WM_DELETE_WINDOW", on_closing)
                app.mainloop()
            except Exception as e:
                print(f"⚠️ Impossible de lancer l'interface graphique: {e}")
                print("📟 Passage en mode console...")
                platform.interactive_mode()
        else:
            print("\n⚠️ Aucune clé API Groq trouvée (ou clé invalide)")
            print("   Obtenez une clé gratuite sur https://console.groq.com")
            print("   Créez un fichier .env avec: GROQ_API_KEY=votre_cle")
            print("\n📟 Démarrage en mode console sans assistant IA...")
            platform.interactive_mode()
        
    except KeyboardInterrupt:
        print("\n\n⚠️ Interruption reçue...")
    except Exception as e:
        print(f"\n❌ Erreur: {e}")
        import traceback
        traceback.print_exc()
    finally:
        platform.stop()
        print("\n👋 Au revoir!")


def cli_mode():
    """Mode CLI sans interface graphique."""
    from platform_app import DeliveryPlatform
    
    platform = DeliveryPlatform(num_partitions=4)
    
    try:
        platform.start()
        platform.interactive_mode()
    except KeyboardInterrupt:
        print("\n\n⚠️ Interruption reçue...")
    except Exception as e:
        print(f"\n❌ Erreur: {e}")
    finally:
        platform.stop()
        print("\n👋 Au revoir!")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--cli":
        cli_mode()
    else:
        main()