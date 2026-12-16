def step_cycle(self):
        internal = self.fetch_internal_metrics()
        external = self.fetch_external_market()
        
        # Calculate Delta before committing to disk
        try:
            with open(self.target_log, 'r', encoding='utf-8') as f:
                last_line = f.readlines()[-1]
            last_price = self.parse_price(last_line)
            delta = abs(float(external) - last_price) if last_price and external != "Unreachable" else 0
        except:
            delta = 0

        synthesized_summary = self.ask_engine_to_synthesize(internal, external)
        
        # Add High-Priority Flagging
        priority = " [!] VOLATILITY WARNING" if delta >= 15.00 else ""
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")
        log_line = f"{timestamp} - [Unified State]{priority} {synthesized_summary}\n"
        
        try:
            with open(self.target_log, 'a', encoding='utf-8') as f:
                f.write(log_line)
            print(f"[{timestamp}] [+] Unified matrix committed. Delta: ${delta:.2f}{priority}")
        except Exception as e:
            print(f"[-] Log write error: {e}")