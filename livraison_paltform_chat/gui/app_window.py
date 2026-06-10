"""Interface graphique complète pour la plateforme de livraison."""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
import time
import os
from datetime import datetime

# Imports pour l'assistant
try:
    from ai_assistant import ChatBot, load_api_key, QueryEngine
    AI_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ Assistant IA non disponible: {e}")
    AI_AVAILABLE = False


class DeliveryPlatformApp(tk.Tk):
    """Application principale avec dashboard et assistant IA."""
    
    def __init__(self, platform_instance):
        super().__init__()
        
        self.platform = platform_instance
        self.bot = None
        self.query_engine = None
        
        self.title("📦 Plateforme de Livraison - Assistant IA")
        self.geometry("1200x700")
        self.minsize(900, 500)
        self.configure(bg="#1a1a2e")
        
        # Charger l'API key et initialiser l'assistant
        self._init_assistant()
        
        self._build_ui()
        self._start_updates()
        
        # Welcome message
        if self.bot:
            self._add_assistant_message("👋 Bonjour! Je suis votre assistant pour la plateforme de livraison.\n\nPosez-moi des questions comme :\n• Statistiques globales\n• Statut de la commande ORD-xxx\n• Performance du livreur CRR-xx\n• Activité par ville")
        else:
            self._add_assistant_message("⚠️ Assistant IA non disponible. Vérifiez votre clé API Groq dans le fichier .env\n\nLe tableau de bord continue de fonctionner normalement.")
    
    def _init_assistant(self):
        """Initialise l'assistant IA."""
        try:
            from ai_assistant import load_api_key, ChatBot, QueryEngine
            
            api_key = load_api_key()
            if api_key:
                print(f"✓ Clé API chargée: {api_key[:10]}...")
                self.bot = ChatBot(api_key=api_key)  # Utilise le modèle par défaut corrigé
                self.query_engine = QueryEngine(
                    self.platform.order_service,
                    self.platform.consumer_a,
                    self.platform.consumer_b,
                    self.platform.broker
                )
                print("✓ Assistant IA initialisé avec succès")
                # Test rapide
                self.bot.send_message("Test")
                print("✓ Connexion à Groq API réussie")
            else:
                print("❌ Aucune clé API trouvée")
        except Exception as e:
            print(f"❌ Erreur initialisation assistant: {e}")
            import traceback
            traceback.print_exc()
    
    def _build_ui(self):
        """Construit l'interface utilisateur."""
        # Panneau principal divisé en deux
        main_pane = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        main_pane.pack(fill=tk.BOTH, expand=True)
        
        # Panneau gauche - Dashboard
        left_frame = tk.Frame(main_pane, bg="#16213e")
        main_pane.add(left_frame, weight=1)
        
        # Panneau droit - Chat
        right_frame = tk.Frame(main_pane, bg="#1a1a2e")
        main_pane.add(right_frame, weight=1)
        
        # --- Dashboard (gauche) ---
        self._build_dashboard(left_frame)
        
        # --- Chat (droite) ---
        self._build_chat(right_frame)
    
    def _build_dashboard(self, parent):
        """Construit le tableau de bord."""
        # En-tête
        header = tk.Frame(parent, bg="#0f3460", pady=10)
        header.pack(fill=tk.X)
        
        tk.Label(
            header,
            text="📊 TABLEAU DE BORD",
            bg="#0f3460",
            fg="#eaeaea",
            font=("Segoe UI", 14, "bold")
        ).pack()
        
        # Zone de statistiques scrollable
        self.stats_text = scrolledtext.ScrolledText(
            parent,
            bg="#16213e",
            fg="#eaeaea",
            font=("Consolas", 10),
            wrap=tk.WORD,
            relief=tk.FLAT,
            height=20
        )
        self.stats_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Boutons d'action
        btn_frame = tk.Frame(parent, bg="#16213e")
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Button(
            btn_frame,
            text="🔄 Actualiser",
            command=self._refresh_stats,
            bg="#e94560",
            fg="white",
            font=("Segoe UI", 10),
            relief=tk.FLAT,
            padx=15,
            pady=5,
            cursor="hand2"
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            btn_frame,
            text="📄 Exporter Rapport",
            command=self._export_report,
            bg="#0f3460",
            fg="white",
            font=("Segoe UI", 10),
            relief=tk.FLAT,
            padx=15,
            pady=5,
            cursor="hand2"
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            btn_frame,
            text="📦 Envoyer Commandes Test",
            command=self._send_test_orders,
            bg="#e94560",
            fg="white",
            font=("Segoe UI", 10),
            relief=tk.FLAT,
            padx=15,
            pady=5,
            cursor="hand2"
        ).pack(side=tk.LEFT, padx=5)
    
    def _build_chat(self, parent):
        """Construit l'interface de chat."""
        # En-tête
        header = tk.Frame(parent, bg="#0f3460", pady=10)
        header.pack(fill=tk.X)
        
        tk.Label(
            header,
            text="🤖 ASSISTANT IA",
            bg="#0f3460",
            fg="#eaeaea",
            font=("Segoe UI", 14, "bold")
        ).pack(side=tk.LEFT, padx=15)
        
        tk.Button(
            header,
            text="🗑 Effacer",
            command=self._clear_chat,
            bg="#e94560",
            fg="white",
            font=("Segoe UI", 9),
            relief=tk.FLAT,
            padx=10,
            pady=3,
            cursor="hand2"
        ).pack(side=tk.RIGHT, padx=15)
        
        # Zone de messages
        self.chat_area = tk.Frame(parent, bg="#1a1a2e")
        self.chat_area.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Canvas pour le scroll
        self.chat_canvas = tk.Canvas(
            self.chat_area,
            bg="#1a1a2e",
            highlightthickness=0
        )
        scrollbar = tk.Scrollbar(self.chat_area, orient=tk.VERTICAL, command=self.chat_canvas.yview)
        self.chat_canvas.configure(yscrollcommand=scrollbar.set)
        
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.chat_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.messages_frame = tk.Frame(self.chat_canvas, bg="#1a1a2e")
        self.chat_canvas.create_window((0, 0), window=self.messages_frame, anchor="nw")
        
        self.messages_frame.bind("<Configure>", self._on_frame_configure)
        self.chat_canvas.bind("<Configure>", self._on_canvas_configure)
        self.chat_canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        
        # Zone de saisie
        input_frame = tk.Frame(parent, bg="#16213e", pady=10)
        input_frame.pack(fill=tk.X, side=tk.BOTTOM)
        
        self.input_entry = tk.Entry(
            input_frame,
            bg="#0f3460",
            fg="#eaeaea",
            font=("Segoe UI", 11),
            insertbackground="#eaeaea",
            relief=tk.FLAT
        )
        self.input_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(15, 5), pady=5)
        self.input_entry.bind("<Return>", lambda e: self._send_message())
        
        self.send_btn = tk.Button(
            input_frame,
            text="Envoyer ➤",
            command=self._send_message,
            bg="#e94560",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            relief=tk.FLAT,
            padx=15,
            pady=5,
            cursor="hand2"
        )
        self.send_btn.pack(side=tk.RIGHT, padx=15)
        
        # Suggestions
        suggestions_frame = tk.Frame(parent, bg="#16213e")
        suggestions_frame.pack(fill=tk.X, side=tk.BOTTOM, padx=10, pady=(0, 10))
        
        suggestions = [
            "📊 Statistiques globales",
            "👤 Performance livreur CRR-01",
            "🏙️ Activité par ville",
            "📦 État commande ORD-20250604-0001"
        ]
        
        for suggestion in suggestions:
            btn = tk.Button(
                suggestions_frame,
                text=suggestion,
                command=lambda s=suggestion: self._use_suggestion(s),
                bg="#0f3460",
                fg="#eaeaea",
                font=("Segoe UI", 9),
                relief=tk.FLAT,
                padx=8,
                pady=3,
                cursor="hand2"
            )
            btn.pack(side=tk.LEFT, padx=5)
    
    def _send_test_orders(self):
        """Envoie des commandes de test."""
        if self.platform:
            self._add_assistant_message("📦 Envoi des commandes de test en cours...")
            threading.Thread(target=self._do_send_test_orders, daemon=True).start()
    
    def _do_send_test_orders(self):
        """Exécute l'envoi des commandes de test."""
        self.platform.send_test_orders()
        self.after(0, lambda: self._add_assistant_message("✅ Commandes de test envoyées ! Rafraîchissez le tableau de bord."))
        self.after(0, self._refresh_stats)
    
    def _add_message(self, sender: str, text: str, is_user: bool):
        """Ajoute un message dans la zone de chat."""
        frame = tk.Frame(self.messages_frame, bg="#1a1a2e")
        frame.pack(fill=tk.X, pady=5, padx=10)
        
        align = tk.RIGHT if is_user else tk.LEFT
        color = "#0e2f57" if is_user else "#e94560"
        name_color = "#a0a0b0"
        
        tk.Label(
            frame,
            text=sender,
            bg="#1a1a2e",
            fg=name_color,
            font=("Segoe UI", 8, "bold"),
            anchor=align
        ).pack(fill=tk.X, padx=5)
        
        bubble = tk.Label(
            frame,
            text=text,
            bg=color,
            fg="white",
            font=("Segoe UI", 10),
            wraplength=450,
            justify=tk.LEFT,
            padx=12,
            pady=8
        )
        bubble.pack(anchor=align, padx=5, pady=2)
        
        self._scroll_to_bottom()
    
    def _add_assistant_message(self, text: str):
        """Ajoute un message de l'assistant."""
        self._add_message("🤖 Assistant", text, False)
    
    def _add_user_message(self, text: str):
        """Ajoute un message de l'utilisateur."""
        self._add_message("👤 Vous", text, True)
    
    def _send_message(self):
        """Envoie un message à l'assistant."""
        user_text = self.input_entry.get().strip()
        if not user_text:
            return
        
        self.input_entry.delete(0, tk.END)
        self._add_user_message(user_text)
        
        self.send_btn.config(state=tk.DISABLED, text="⏳ Envoi...")
        
        def process():
            response = self._get_response(user_text)
            self.after(0, lambda: self._on_response(response))
        
        threading.Thread(target=process, daemon=True).start()
    
    def _get_response(self, user_text: str) -> str:
        """Obtient une réponse de l'assistant."""
        # Essayer d'abord avec le moteur de requêtes local
        if self.query_engine:
            try:
                local_answer = self.query_engine.process_question(user_text)
                if local_answer:
                    return local_answer
            except Exception as e:
                print(f"Erreur query engine: {e}")
        
        # Sinon utiliser l'API
        if self.bot:
            try:
                context = self.query_engine.get_all_context() if self.query_engine else ""
                return self.bot.send_message(user_text, context=context)
            except Exception as e:
                return f"❌ Erreur API: {str(e)}"
        
        return "❌ Assistant non disponible. Vérifiez votre clé API dans le fichier .env"
    
    def _on_response(self, response: str):
        """Affiche la réponse de l'assistant."""
        self._add_assistant_message(response)
        self.send_btn.config(state=tk.NORMAL, text="Envoyer ➤")
        self.input_entry.focus_set()
    
    def _use_suggestion(self, suggestion: str):
        """Utilise une suggestion."""
        self.input_entry.delete(0, tk.END)
        self.input_entry.insert(0, suggestion)
        self._send_message()
    
    def _clear_chat(self):
        """Efface l'historique du chat."""
        for widget in self.messages_frame.winfo_children():
            widget.destroy()
        if self.bot:
            self.bot.clear_history()
        self._add_assistant_message("🔄 Chat effacé! Comment puis-je vous aider?")
    
    def _refresh_stats(self):
        """Actualise les statistiques affichées."""
        if not self.platform or not self.platform.consumer_a:
            return
        
        stats = self.platform.consumer_a.get_stats()
        
        self.stats_text.delete(1.0, tk.END)
        
        self.stats_text.insert(tk.END, "═" * 50 + "\n")
        self.stats_text.insert(tk.END, f"📊 MISE À JOUR: {datetime.now().strftime('%H:%M:%S')}\n")
        self.stats_text.insert(tk.END, "═" * 50 + "\n\n")
        
        self.stats_text.insert(tk.END, "📈 INDICATEURS GLOBAUX\n")
        self.stats_text.insert(tk.END, "─" * 30 + "\n")
        self.stats_text.insert(tk.END, f"Commandes créées    : {stats['total_created']:>8}\n")
        self.stats_text.insert(tk.END, f"Livraisons réussies : {stats['total_delivered']:>8}\n")
        self.stats_text.insert(tk.END, f"Livraisons échouées : {stats['total_failed']:>8}\n")
        self.stats_text.insert(tk.END, f"Commandes annulées  : {stats['total_cancelled']:>8}\n")
        self.stats_text.insert(tk.END, f"Taux de succès      : {stats['success_rate']:>7.1f}%\n")
        self.stats_text.insert(tk.END, f"Backlog             : {stats['backlog']:>8}\n\n")
        
        self.stats_text.insert(tk.END, "🏙️ ACTIVITÉ PAR VILLE\n")
        self.stats_text.insert(tk.END, "─" * 30 + "\n")
        if stats['by_city']:
            for city, city_stats in stats['by_city'].items():
                total = sum(city_stats.values())
                delivered = city_stats.get('order_delivered', 0)
                self.stats_text.insert(tk.END, f"{city:12} : {total:>3} cmd, {delivered:>3} livrées\n")
        else:
            self.stats_text.insert(tk.END, "Aucune donnée\n")
        
        if self.platform.consumer_b:
            self.stats_text.insert(tk.END, "\n👤 STATS LIVREURS\n")
            self.stats_text.insert(tk.END, "─" * 30 + "\n")
            self.stats_text.insert(tk.END, f"Total livraisons : {self.platform.consumer_b.total_deliveries}\n")
            self.stats_text.insert(tk.END, f"Total échecs     : {self.platform.consumer_b.total_failures}\n")
        
        self.stats_text.see(tk.END)
    
    def _export_report(self):
        """Exporte un rapport."""
        if self.platform.dashboard:
            filename = f"rapport_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            self.platform.dashboard.export_report(filename)
            self._add_assistant_message(f"📄 Rapport exporté vers '{filename}'")
    
    def _start_updates(self):
        """Démarre les mises à jour automatiques du dashboard."""
        def update_loop():
            while True:
                try:
                    self.after(0, self._refresh_stats)
                except:
                    pass
                time.sleep(10)
        
        threading.Thread(target=update_loop, daemon=True).start()
    
    def _on_frame_configure(self, event):
        self.chat_canvas.configure(scrollregion=self.chat_canvas.bbox("all"))
    
    def _on_canvas_configure(self, event):
        self.chat_canvas.itemconfig(1, width=event.width)
    
    def _on_mousewheel(self, event):
        self.chat_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
    
    def _scroll_to_bottom(self):
        self.chat_canvas.update_idletasks()
        self.chat_canvas.yview_moveto(1.0)